from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from core.database import get_db
from models.chat import ChatRecord

router = APIRouter(
    prefix="/api/auto",
    tags=["主动消息"]
)

@router.get("/new_message")
def get_new_message(last_id: int = 0, db: Session = Depends(get_db)):
    """查询比 last_id 更大的 AI 消息（供 Flutter 端轮询使用）"""
    msg = db.query(ChatRecord)\
        .filter(ChatRecord.sender == "ai")\
        .filter(ChatRecord.id > last_id)\
        .order_by(ChatRecord.id.desc())\
        .first()

    if not msg:
        return {"has_new": False, "message": None}

    return {
        "has_new": True,
        "message": {
            "id": msg.id,
            "content": msg.content,
            "created_at": msg.created_at
        }
    }