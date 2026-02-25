import httpx
from src.core.config import settings
from datetime import datetime

async def send_feishu_alert(title: str, url: str, published_days: int, current_views: int, velocity: int, trigger_reason: str):
    """
    发送 Markdown 卡片到飞书机器人
    """
    if not settings.feishu_webhook_url:
        print("未配置 feishu_webhook_url，跳过报警推流")
        return

    today_str = datetime.now().strftime("%Y-%m-%d")

    card_content = {
        "msg_type": "interactive",
        "card": {
            "config": {
                "wide_screen_mode": True
            },
            "header": {
                "title": {
                    "tag": "plain_text",
                    "content": "🚨 【爆款雷达预警】发现高潜力视频！"
                },
                "template": "red"
            },
            "elements": [
                {
                    "tag": "markdown",
                    "content": f"**标题**： [{title}]({url})\n"
                               f"**发布时间**： {today_str} (发布第 {published_days} 天)\n"
                               f"**当前播放量**： 📈 {current_views:,}\n"
                               f"**今日新增播放**： 🔥 +{velocity:,} (极速飙升中！)\n"
                               f"**触发原因**： {trigger_reason}"
                },
                {
                    "tag": "hr"
                },
                {
                    "tag": "markdown",
                    "content": "👉 *请尽快前往系统后台查看并拆解脚本！*"
                }
            ]
        }
    }

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(settings.feishu_webhook_url, json=card_content)
            resp.raise_for_status()
        except Exception as e:
            print(f"发送飞书报警失败: {e}")

