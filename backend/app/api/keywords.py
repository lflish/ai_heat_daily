"""
关键词管理 API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import Keyword
from ..schemas import KeywordCreate, KeywordUpdate, KeywordResponse

router = APIRouter(prefix="/api/keywords", tags=["keywords"])


@router.post("/", response_model=KeywordResponse, status_code=201)
def create_keyword(keyword: KeywordCreate, db: Session = Depends(get_db)):
    """创建新关键词"""
    # 检查是否已存在
    existing = db.query(Keyword).filter(Keyword.keyword == keyword.keyword).first()
    if existing:
        raise HTTPException(status_code=400, detail="关键词已存在")

    db_keyword = Keyword(**keyword.model_dump())
    db.add(db_keyword)
    db.commit()
    db.refresh(db_keyword)
    return db_keyword


@router.get("/", response_model=List[KeywordResponse])
def list_keywords(
    enabled: bool = None,
    category: str = None,
    db: Session = Depends(get_db)
):
    """获取关键词列表"""
    query = db.query(Keyword)

    if enabled is not None:
        query = query.filter(Keyword.enabled == enabled)
    if category:
        query = query.filter(Keyword.category == category)

    return query.order_by(Keyword.created_at.desc()).all()


@router.get("/{keyword_id}", response_model=KeywordResponse)
def get_keyword(keyword_id: int, db: Session = Depends(get_db)):
    """获取单个关键词"""
    keyword = db.query(Keyword).filter(Keyword.id == keyword_id).first()
    if not keyword:
        raise HTTPException(status_code=404, detail="关键词不存在")
    return keyword


@router.put("/{keyword_id}", response_model=KeywordResponse)
def update_keyword(
    keyword_id: int,
    keyword_update: KeywordUpdate,
    db: Session = Depends(get_db)
):
    """更新关键词"""
    keyword = db.query(Keyword).filter(Keyword.id == keyword_id).first()
    if not keyword:
        raise HTTPException(status_code=404, detail="关键词不存在")

    update_data = keyword_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(keyword, field, value)

    db.commit()
    db.refresh(keyword)
    return keyword


@router.delete("/{keyword_id}", status_code=204)
def delete_keyword(keyword_id: int, db: Session = Depends(get_db)):
    """删除关键词"""
    keyword = db.query(Keyword).filter(Keyword.id == keyword_id).first()
    if not keyword:
        raise HTTPException(status_code=404, detail="关键词不存在")

    db.delete(keyword)
    db.commit()
    return None
