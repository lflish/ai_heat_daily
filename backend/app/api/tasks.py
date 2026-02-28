"""
任务管理 API
"""
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import ScrapeTask, Keyword
from ..schemas import ScrapeTaskResponse, TaskTriggerRequest, TaskTriggerResponse
import logging

router = APIRouter(prefix="/api/tasks", tags=["tasks"])
logger = logging.getLogger(__name__)


@router.post("/trigger", response_model=TaskTriggerResponse)
async def trigger_scrape(
    request: TaskTriggerRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """手动触发抓取任务"""
    # 获取要抓取的关键词
    if request.keyword_ids:
        keywords = db.query(Keyword).filter(
            Keyword.id.in_(request.keyword_ids),
            Keyword.enabled == True
        ).all()
    else:
        keywords = db.query(Keyword).filter(Keyword.enabled == True).all()

    if not keywords:
        return TaskTriggerResponse(
            message="没有找到启用的关键词",
            triggered_keywords=[]
        )

    # 添加后台任务
    from ..scheduler.jobs import run_scrape_job
    background_tasks.add_task(run_scrape_job, [k.id for k in keywords])

    return TaskTriggerResponse(
        message=f"已触发 {len(keywords)} 个关键词的抓取任务",
        triggered_keywords=[k.keyword for k in keywords]
    )


@router.get("/status", response_model=dict)
def get_task_status(db: Session = Depends(get_db)):
    """获取任务执行状态统计"""
    from sqlalchemy import func

    # 统计各状态的任务数量
    status_counts = (
        db.query(ScrapeTask.status, func.count(ScrapeTask.id))
        .group_by(ScrapeTask.status)
        .all()
    )

    status_dict = {status: count for status, count in status_counts}

    # 获取最近一次任务
    latest_task = (
        db.query(ScrapeTask)
        .order_by(ScrapeTask.created_at.desc())
        .first()
    )

    return {
        "status_counts": status_dict,
        "latest_task": {
            "id": latest_task.id,
            "status": latest_task.status,
            "created_at": latest_task.created_at,
            "tweets_found": latest_task.tweets_found
        } if latest_task else None
    }


@router.get("/history", response_model=List[ScrapeTaskResponse])
def get_task_history(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """获取历史任务记录"""
    tasks = (
        db.query(ScrapeTask)
        .order_by(ScrapeTask.created_at.desc())
        .limit(limit)
        .all()
    )
    return tasks
