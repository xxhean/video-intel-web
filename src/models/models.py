import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime, Boolean
from sqlalchemy.types import Uuid as UUID
from src.core.database import Base

class Video(Base):
    __tablename__ = "videos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    video_id = Column(String, unique=True, index=True, nullable=False)
    url = Column(String, nullable=False)
    title = Column(String, nullable=False)
    cover_url = Column(String, nullable=True)
    
    channel_id = Column(String, index=True)
    channel_name = Column(String)
    
    published_at = Column(DateTime, nullable=True)
    
    initial_views = Column(Integer, default=0)
    current_views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    
    last_views = Column(Integer, default=0) # 昨天的播放量，用于计算日增量
    growth = Column(Integer, default=0)
    video_type = Column(String, default="长视频")
    
    is_alerted = Column(Boolean, default=False)
    
    added_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class FollowedChannel(Base):
    __tablename__ = "followed_channels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    channel_id = Column(String, unique=True, index=True, nullable=False)
    title = Column(String)
    added_at = Column(DateTime, default=datetime.utcnow)
