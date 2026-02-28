"""
Pydantic 数据模型
用于 API 请求和响应的数据验证
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List


# ==================== 关键词相关 ====================

class KeywordBase(BaseModel):
    keyword: str = Field(..., max_length=200, description="关键词")
    enabled: bool = Field(default=True, description="是否启用")
    category: str = Field(default="未分类", max_length=100, description="分类")


class KeywordCreate(KeywordBase):
    pass


class KeywordUpdate(BaseModel):
    keyword: Optional[str] = Field(None, max_length=200)
    enabled: Optional[bool] = None
    category: Optional[str] = Field(None, max_length=100)


class KeywordResponse(KeywordBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ==================== 抓取任务相关 ====================

class ScrapeTaskResponse(BaseModel):
    id: int
    keyword_id: int
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    tweets_found: int
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== 推文相关 ====================

class TweetBase(BaseModel):
    tweet_id: str
    author: str
    author_handle: Optional[str]
    content: str
    url: str
    published_at: Optional[datetime]
    likes: int = 0
    retweets: int = 0
    replies: int = 0


class TweetResponse(TweetBase):
    id: int
    scraped_at: datetime
    keyword_id: Optional[int]

    class Config:
        from_attributes = True


# ==================== AI 分析相关 ====================

class AIAnalysisBase(BaseModel):
    is_important: bool
    importance_score: float = Field(..., ge=1, le=10, description="重要性评分 1-10")
    summary: Optional[str]
    tags: Optional[List[str]]
    reasoning: Optional[str]


class AIAnalysisResponse(AIAnalysisBase):
    id: int
    tweet_id: int
    analyzed_at: datetime

    class Config:
        from_attributes = True


# ==================== 组合响应 ====================

class TweetWithAnalysis(TweetResponse):
    """推文及其 AI 分析结果"""
    ai_analysis: Optional[AIAnalysisResponse] = None


# ==================== 任务触发 ====================

class TaskTriggerRequest(BaseModel):
    keyword_ids: Optional[List[int]] = Field(None, description="指定关键词 ID 列表，为空则抓取所有启用的关键词")


class TaskTriggerResponse(BaseModel):
    message: str
    triggered_keywords: List[str]
