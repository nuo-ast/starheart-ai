from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from core.database import get_db
from models.chat import MemorialDay
from datetime import datetime, date, timedelta
import logging

router = APIRouter(tags=["纪念日"])

logger = logging.getLogger(__name__)


def calculate_countdown(memorial: MemorialDay, today: date):
    """计算纪念日倒计时信息"""
    # 使用原始日期计算，带上年份
    target_date = memorial.target_date
    days_until = (target_date - today).days
    is_past = days_until < 0
    next_target = target_date
    
    # 生成倒计时文本
    is_today = days_until == 0
    
    if is_today:
        text = "今天"
        status = "今天"
    elif days_until == 1:
        text = "明天"
        status = "即将到来"
    elif days_until > 0:
        text = f"还有{days_until}天"
        status = "即将到来"
    elif days_until == -1:
        text = "昨天"
        status = "已过"
    else:
        text = f"已经{abs(days_until)}天"
        status = "已过"
    
    return {
        "days_until": days_until,
        "text": text,
        "status": status,
        "is_today": is_today,
        "is_past": is_past,
        "next_target": next_target.strftime("%Y-%m-%d")
    }

# ==============================
# 纪念日管理接口
# ==============================

class MemorialCreate(BaseModel):
    title: str
    target_date: str  # "YYYY-MM-DD"
    is_year_cycle: bool = True
    remind_days: int = 3


@router.post("/")
def add_memorial(
    data: MemorialCreate,
    db: Session = Depends(get_db)
):
    """新增纪念日"""
    try:
        target_dt = datetime.strptime(data.target_date, "%Y-%m-%d").date()
        
        memorial = MemorialDay(
            user_id=1,
            title=data.title,
            target_date=target_dt,
            is_year_cycle=data.is_year_cycle,
            remind_days=data.remind_days
        )
        db.add(memorial)
        db.commit()
        db.refresh(memorial)
        
        logger.info(f"纪念日已添加: {data.title}")
        return {
            "id": memorial.id,
            "title": memorial.title,
            "target_date": data.target_date,
            "is_year_cycle": memorial.is_year_cycle,
            "remind_days": memorial.remind_days
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用YYYY-MM-DD")
    except Exception as e:
        logger.error(f"添加纪念日失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")


@router.get("/")
def get_memorials(
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """查询纪念日列表（自动计算距离天数）"""
    try:
        query = db.query(MemorialDay).filter(MemorialDay.user_id == 1)
        total = query.count()
        memorials = query.order_by(MemorialDay.target_date)\
            .offset((page - 1) * limit)\
            .limit(limit)\
            .all()
        
        today = date.today()
        result = []
        
        for m in memorials:
            # 计算距离天数和倒计时文本
            countdown_info = calculate_countdown(m, today)
            
            result.append({
                "id": m.id,
                "title": m.title,
                "target_date": m.target_date.strftime("%Y-%m-%d"),
                "is_year_cycle": m.is_year_cycle,
                "remind_days": m.remind_days,
                "days_until": countdown_info["days_until"],
                "countdown_text": countdown_info["text"],
                "status": countdown_info["status"],
                "is_today": countdown_info["is_today"],
                "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return {
            "data": result,
            "total": total,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        logger.error(f"查询纪念日失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.get("/{memorial_id}")
def get_memorial_detail(
    memorial_id: int,
    db: Session = Depends(get_db)
):
    """获取纪念日详情"""
    try:
        memorial = db.query(MemorialDay).filter(
            MemorialDay.id == memorial_id,
            MemorialDay.user_id == 1
        ).first()
        
        if not memorial:
            raise HTTPException(status_code=404, detail="纪念日不存在")
        
        today = date.today()
        countdown_info = calculate_countdown(memorial, today)
        
        return {
            "id": memorial.id,
            "title": memorial.title,
            "target_date": memorial.target_date.strftime("%Y-%m-%d"),
            "is_year_cycle": memorial.is_year_cycle,
            "remind_days": memorial.remind_days,
            "days_until": countdown_info["days_until"],
            "countdown_text": countdown_info["text"],
            "status": countdown_info["status"],
            "is_today": countdown_info["is_today"],
            "created_at": memorial.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询纪念日详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.delete("/{memorial_id}")
def delete_memorial(
    memorial_id: int,
    db: Session = Depends(get_db)
):
    """删除纪念日"""
    try:
        memorial = db.query(MemorialDay).filter(
            MemorialDay.id == memorial_id,
            MemorialDay.user_id == 1
        ).first()
        
        if not memorial:
            raise HTTPException(status_code=404, detail="纪念日不存在")
        
        db.delete(memorial)
        db.commit()
        logger.info(f"纪念日已删除，ID: {memorial_id}")
        return {"message": "纪念日删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除纪念日失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")