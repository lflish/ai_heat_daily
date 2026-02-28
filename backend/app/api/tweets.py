"""
推文查询 API
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from ..database import get_db
from ..models import Tweet, AIAnalysis, Keyword
from ..schemas import TweetWithAnalysis

router = APIRouter(prefix="/api/tweets", tags=["tweets"])


@router.get("/", response_model=List[TweetWithAnalysis])
def list_tweets(
    keyword_id: Optional[int] = Query(None, description="按关键词筛选"),
    important_only: bool = Query(True, description="只显示重要推文"),
    min_score: float = Query(0, description="最低重要性评分"),
    limit: int = Query(50, description="返回数量限制"),
    offset: int = Query(0, description="偏移量"),
    db: Session = Depends(get_db)
):
    """获取推文列表"""
    query = db.query(Tweet).options(joinedload(Tweet.ai_analysis))

    # 筛选条件
    if keyword_id:
        query = query.filter(Tweet.keyword_id == keyword_id)

    # 只显示有 AI 分析结果的推文
    query = query.join(AIAnalysis)

    if important_only:
        query = query.filter(AIAnalysis.is_important == True)

    if min_score > 0:
        query = query.filter(AIAnalysis.importance_score >= min_score)

    # 按重要性评分和抓取时间排序
    query = query.order_by(
        AIAnalysis.importance_score.desc(),
        Tweet.scraped_at.desc()
    )

    # 分页
    tweets = query.offset(offset).limit(limit).all()

    return tweets


@router.get("/trending", response_model=List[TweetWithAnalysis])
def get_trending_tweets(
    hours: int = Query(24, description="过去多少小时内的推文"),
    limit: int = Query(20, description="返回数量"),
    db: Session = Depends(get_db)
):
    """获取热门推文（按互动数排序）"""
    from datetime import datetime, timedelta

    cutoff_time = datetime.utcnow() - timedelta(hours=hours)

    tweets = (
        db.query(Tweet)
        .options(joinedload(Tweet.ai_analysis))
        .join(AIAnalysis)
        .filter(AIAnalysis.is_important == True)
        .filter(Tweet.scraped_at >= cutoff_time)
        .order_by((Tweet.likes + Tweet.retweets * 2).desc())
        .limit(limit)
        .all()
    )

    return tweets


@router.get("/by-keyword/{keyword}", response_model=List[TweetWithAnalysis])
def get_tweets_by_keyword(
    keyword: str,
    limit: int = Query(50, description="返回数量"),
    db: Session = Depends(get_db)
):
    """按关键词名称查询推文"""
    keyword_obj = db.query(Keyword).filter(Keyword.keyword == keyword).first()
    if not keyword_obj:
        raise HTTPException(status_code=404, detail="关键词不存在")

    tweets = (
        db.query(Tweet)
        .options(joinedload(Tweet.ai_analysis))
        .filter(Tweet.keyword_id == keyword_obj.id)
        .join(AIAnalysis)
        .filter(AIAnalysis.is_important == True)
        .order_by(AIAnalysis.importance_score.desc())
        .limit(limit)
        .all()
    )

    return tweets


@router.get("/{tweet_id}", response_model=TweetWithAnalysis)
def get_tweet(tweet_id: int, db: Session = Depends(get_db)):
    """获取单条推文详情"""
    tweet = (
        db.query(Tweet)
        .options(joinedload(Tweet.ai_analysis))
        .filter(Tweet.id == tweet_id)
        .first()
    )

    if not tweet:
        raise HTTPException(status_code=404, detail="推文不存在")

    return tweet
