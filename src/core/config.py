from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

class Settings(BaseSettings):
    youtube_api_key: str = ""
    feishu_webhook_url: str = ""
    database_url: str = "postgresql://video_admin:secure_password_here@db:5432/video_intel"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
