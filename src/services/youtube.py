import httpx
from datetime import datetime
from typing import Dict, Any, Optional

from src.core.config import settings

class YouTubeClient:
    BASE_URL = "https://www.googleapis.com/youtube/v3"

    def __init__(self):
        self.api_key = settings.youtube_api_key

    async def get_video_info(self, video_id: str) -> Optional[Dict[str, Any]]:
        """调用 YouTube API 获取单个视频详情"""
        if not self.api_key:
            return None

        url = f"{self.BASE_URL}/videos"
        params = {
            "part": "snippet,statistics",
            "id": video_id,
            "key": self.api_key
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            if not data.get("items"):
                return None

            item = data["items"][0]
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})

            # 解析高清晰度封面
            thumbnails = snippet.get("thumbnails", {})
            cover_url = ""
            for res in ["maxres", "standard", "high", "medium", "default"]:
                if res in thumbnails:
                    cover_url = thumbnails[res]["url"]
                    break

            # 转换发布的 ISO 8601 时间串到 datetime
            published_str = snippet.get("publishedAt", "")
            published_at = None
            if published_str:
                # 去掉结尾 'Z' 并补全为 timezone-naive
                published_str = published_str.replace("Z", "+00:00")
                published_at = datetime.fromisoformat(published_str).replace(tzinfo=None)

            return {
                "title": snippet.get("title", ""),
                "channel_id": snippet.get("channelId", ""),
                "channel_name": snippet.get("channelTitle", ""),
                "published_at": published_at,
                "cover_url": cover_url,
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
            }

youtube_client = YouTubeClient()
