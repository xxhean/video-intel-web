import asyncio
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.core.database import SessionLocal
from src.models.models import Video
from src.services.youtube import youtube_client
from src.services.feishu import send_feishu_alert

scheduler = AsyncIOScheduler()

async def process_video_updates():
    """定期巡查与爆款判定调度任务"""
    db: Session = SessionLocal()
    try:
        now = datetime.utcnow()
        videos = db.query(Video).all()
        
        for video in videos:
            if not video.published_at:
                continue

            days_since_published = (now - video.published_at).days
            days_since_updated = (now - video.updated_at).days if video.updated_at else 999

            # 判断是否需要走 YouTube API 更新
            needs_update = False
            
            if days_since_published <= 7:
                if days_since_updated >= 1:
                    needs_update = True
            elif 7 < days_since_published <= 30:
                if days_since_updated >= 10:
                    needs_update = True
            elif 30 < days_since_published <= 180:
                if days_since_updated >= 30:
                    needs_update = True
            elif days_since_published > 180:
                if days_since_updated >= 90:
                    needs_update = True

            if not needs_update:
                continue

            # 开始更新
            yt_info = await youtube_client.get_video_info(video.video_id)
            if not yt_info:
                continue

            # 更新 last_views 作为计算日增量的基准，只有每日/定期更新才做该重置
            old_views = video.current_views
            new_views = yt_info["views"]
            
            video.last_views = old_views
            video.current_views = new_views
            video.likes = yt_info["likes"]
            video.comments = yt_info["comments"]
            
            # 计算增量与总涨幅
            velocity = new_views - old_views
            video.growth = new_views - video.initial_views
            
            trigger_reason = ""
            
            # 爆款淘汰：超半年且 < 1,000,000 播放
            if days_since_published > 180 and new_views < 1000000:
                print(f"执行垃圾回收：删除视频 {video.title}，因发布超半年且播放仅 {new_views}")
                db.delete(video)
                db.commit()
                continue
            
            # 爆款雷达预警机制判断
            if days_since_published <= 30 and not video.is_alerted:
                # 判定条件 A: 看总盘绝对大爆款
                if new_views > 300000:
                    trigger_reason = "30天内大爆款发酵成功：总播放量已突破 30万。"
                # 判定条件 B: 看近期增速 (老树新花)
                elif velocity > 20000:
                    trigger_reason = "近期流量极速飙升：单日/阶段新增播放量超过 20000。"
                # 判定条件 C: 发酵早期爆发
                elif days_since_published <= 3 and new_views > 50000:
                    trigger_reason = "3天内新动能显现：播放量已突破 5万。"
                elif days_since_published <= 1 and new_views > 15000:
                    trigger_reason = "首日爆发即刻显现：24小时内播放量超越 1.5万。"

            if trigger_reason:
                await send_feishu_alert(
                    title=video.title,
                    url=video.url,
                    published_days=days_since_published,
                    current_views=new_views,
                    velocity=velocity,
                    trigger_reason=trigger_reason
                )
                video.is_alerted = True

            db.commit()

    except Exception as e:
        print(f"调度任务异常: {e}")
        db.rollback()
    finally:
        db.close()

def start_scheduler():
    scheduler.add_job(process_video_updates, 'cron', hour=2, minute=0, name='daily_metrics_update') # 每天凌晨2点执行
    scheduler.start()
