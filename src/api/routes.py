from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import urllib.parse
from datetime import datetime

from src.core.database import get_db
from src.models.models import Video, FollowedChannel
from src.services.youtube import youtube_client

router = APIRouter(prefix="/api")

class VideoAddRequest(BaseModel):
    url: str

class VideoUpdateResponse(BaseModel):
    id: str
    current_views: int
    growth: int

def extract_video_id(url: str) -> Optional[str]:
    # 简单的 YouTube URL 解析器
    parsed_url = urllib.parse.urlparse(url)
    if "youtu.be" in parsed_url.netloc:
        return parsed_url.path[1:]
    if "youtube.com" in parsed_url.netloc:
        if parsed_url.path == "/watch":
            params = urllib.parse.parse_qs(parsed_url.query)
            return params.get("v", [None])[0]
        elif parsed_url.path.startswith("/shorts/"):
            return parsed_url.path.split("/")[-1]
    return None

@router.post("/videos")
async def add_video(request: VideoAddRequest, db: Session = Depends(get_db)):
    """向系统中新增一个追踪的视频（供 Chrome 插件 / OpenClaw 请求）"""
    video_id = extract_video_id(request.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    # 查重约束
    if db.query(Video).filter(Video.video_id == video_id).first():
        return {"status": "skipped", "msg": "Video already exists."}

    # 调用 YouTube Data API 补全元信息
    yt_info = await youtube_client.get_video_info(video_id)
    if not yt_info:
        raise HTTPException(status_code=500, detail="Failed to fetch info from YouTube API")

    is_shorts = "/shorts/" in request.url.lower() or "shorts" in request.url.lower()

    new_video = Video(
        video_id=video_id,
        url=request.url,
        video_type="Shorts" if is_shorts else "长视频",
        title=yt_info["title"],
        cover_url=yt_info["cover_url"],
        channel_id=yt_info["channel_id"],
        channel_name=yt_info["channel_name"],
        published_at=yt_info["published_at"],
        initial_views=yt_info["views"],
        current_views=yt_info["views"],
        last_views=yt_info["views"],
        likes=yt_info["likes"],
        comments=yt_info["comments"],
    )
    db.add(new_video)
    db.commit()
    db.refresh(new_video)
    return {"status": "success", "video_id": str(new_video.id)}

@router.get("/videos")
def list_videos(filter_mode: str = "all", db: Session = Depends(get_db)):
    """获取视频列表 (供 DataTables)。支持 filter_mode=all 或 filter_mode=followed"""
    
    # 动态构建查询
    followed_channel_ids = {c.channel_id for c in db.query(FollowedChannel).all()}
    
    query = db.query(Video)
    if filter_mode == "followed":
        query = query.filter(Video.channel_id.in_(list(followed_channel_ids)))
        
    videos = query.order_by(Video.added_at.desc()).all()
    now = datetime.utcnow()
    # 返回扁平化字典集合
    result = []
    for v in videos:
        days_since = -1
        if v.published_at:
            days_since = (now - v.published_at).days
            
        result.append({
            "id": str(v.id),
            "cover_url": v.cover_url,
            "title": v.title,
            "url": v.url,
            "channel_id": v.channel_id,
            "channel_name": v.channel_name,
            "published_at": v.published_at.strftime("%Y-%m-%d") if v.published_at else "-",
            "published_days": days_since,
            "video_type": v.video_type,
            "current_views": v.current_views,
            "velocity": getattr(v, "current_views", 0) - getattr(v, "last_views", 0),
            "likes": v.likes,
            "is_alerted": v.is_alerted,
            "is_followed": v.channel_id in followed_channel_ids
        })
    return {"data": result}

@router.delete("/videos/{video_uuid}")
def delete_video(video_uuid: str, db: Session = Depends(get_db)):
    """执行视频物理删除清理"""
    video = db.query(Video).filter(Video.id == video_uuid).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    
    db.delete(video)
    db.commit()
    return {"status": "deleted"}

@router.post("/videos/{video_uuid}/update")
async def force_update_video(video_uuid: str, db: Session = Depends(get_db)):
    """前端直接手动点击刷新指定视频的统计数字接口"""
    video = db.query(Video).filter(Video.id == video_uuid).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    yt_info = await youtube_client.get_video_info(video.video_id)
    if not yt_info:
        raise HTTPException(status_code=500, detail="YouTube API 抓取失败")

    old_views = video.current_views
    video.last_views = old_views
    video.current_views = yt_info["views"]
    video.likes = yt_info["likes"]
    video.comments = yt_info["comments"]
    video.growth = video.current_views - video.initial_views
    video.updated_at = datetime.utcnow()

    db.commit()
    return {"status": "updated", "current_views": video.current_views}


@router.get("/channels")
def list_followed_channels(db: Session = Depends(get_db)):
    """获取我关注的频道列表"""
    channels = db.query(FollowedChannel).order_by(FollowedChannel.added_at.desc()).all()
    return {"data": [{"id": str(c.id), "channel_id": c.channel_id, "title": c.title} for c in channels]}

@router.post("/channels/add")
def add_followed_channel(channel_id: str, title: str, db: Session = Depends(get_db)):
    """前端一键将某个频道加入我的关注池"""
    exists = db.query(FollowedChannel).filter(FollowedChannel.channel_id == channel_id).first()
    if exists:
        return {"status": "skipped", "msg": "Already followed"}
        
    new_channel = FollowedChannel(channel_id=channel_id, title=title)
    db.add(new_channel)
    db.commit()
    return {"status": "success"}

@router.post("/channels/remove")
def remove_followed_channel(channel_id: str, db: Session = Depends(get_db)):
    """从关注对标池中移除博主"""
    target = db.query(FollowedChannel).filter(FollowedChannel.channel_id == channel_id).first()
    if target:
        db.delete(target)
        db.commit()
        return {"status": "success"}
    return {"status": "skipped", "msg": "Not found"}
