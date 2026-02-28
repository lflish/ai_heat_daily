"""
数据库模型定义
Database models using SQLAlchemy ORM
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Keyword(Base):
    """关键词配置表"""
    __tablename__ = "keywords"

    id = Column(Integer, primary_key=True, index=True)
    keyword = Column(String(200), unique=True, nullable=False, index=True)
    enabled = Column(Boolean, default=True, nullable=False)
    category = Column(String(100), default="未分类")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # 关系
    scrape_tasks = relationship("ScrapeTask", back_populates="keyword", cascade="all, delete-orphan")


class ScrapeTask(Base):
    """抓取任务记录表"""
    __tablename__ = "scrape_tasks"

    id = Column(Integer, primary_key=True, index=True)
    keyword_id = Column(Integer, ForeignKey("keywords.id"), nullable=False)
    status = Column(String(50), default="pending", nullable=False)  # pending, running, completed, failed
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    tweets_found = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # 关系
    keyword = relationship("Keyword", back_populates="scrape_tasks")


class Tweet(Base):
    """推文数据表"""
    __tablename__ = "tweets"

    id = Column(Integer, primary_key=True, index=True)
    tweet_id = Column(String(100), unique=True, nullable=False, index=True)
    author = Column(String(200), nullable=False)
    author_handle = Column(String(200), nullable=True)
    content = Column(Text, nullable=False)
    url = Column(String(500), nullable=False)
    published_at = Column(DateTime, nullable=True)
    likes = Column(Integer, default=0)
    retweets = Column(Integer, default=0)
    replies = Column(Integer, default=0)
    scraped_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    keyword_id = Column(Integer, ForeignKey("keywords.id"), nullable=True)

    # 关系
    ai_analysis = relationship("AIAnalysis", back_populates="tweet", uselist=False, cascade="all, delete-orphan")


class AIAnalysis(Base):
    """AI 分析结果表"""
    __tablename__ = "ai_analysis"

    id = Column(Integer, primary_key=True, index=True)
    tweet_id = Column(Integer, ForeignKey("tweets.id"), unique=True, nullable=False)
    is_important = Column(Boolean, default=False, nullable=False, index=True)
    importance_score = Column(Float, nullable=False)  # 1-10
    summary = Column(Text, nullable=True)
    tags = Column(JSON, nullable=True)  # 存储标签列表
    reasoning = Column(Text, nullable=True)
    analyzed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # 关系
    tweet = relationship("Tweet", back_populates="ai_analysis")
