from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from core.database import get_db
from models.letter import Letter, LetterReply
from anthropic import Anthropic, APIError, APIConnectionError
import os
from dotenv import load_dotenv
import logging
from datetime import datetime

# 加载环境变量
load_dotenv()

# Claude 客户端
client = Anthropic(
    api_key=os.getenv("CLAUDE_API_KEY"),
    base_url=os.getenv("CLAUDE_BASE_URL")
)

router = APIRouter(tags=["长信"])

logger = logging.getLogger(__name__)

# ==============================
# 长信模块接口
# ==============================

def analyze_emotion(content: str):
    """情绪意图识别：判断用户情绪类型"""
    happy_keywords = ["开心", "高兴", "快乐", "幸福", "兴奋", "喜悦", "愉快", "满足", "美好", "太棒", "顺利"]
    sad_keywords = ["难过", "伤心", "失落", "沮丧", "失望", "悲伤", "痛苦", "委屈", "孤独", "难受"]
    tired_keywords = ["累", "疲惫", "疲倦", "困", "乏", "想睡", "休息", "好累"]
    
    happy_count = sum(1 for kw in happy_keywords if kw in content)
    sad_count = sum(1 for kw in sad_keywords if kw in content)
    tired_count = sum(1 for kw in tired_keywords if kw in content)
    
    max_count = max(happy_count, sad_count, tired_count)
    
    if max_count == 0:
        return "calm"  # 平静
    elif happy_count == max_count:
        return "happy"  # 开心
    elif sad_count == max_count:
        return "sad"  # 难过
    else:
        return "tired"  # 疲惫


def get_emotion_prompt(emotion: str):
    """根据情绪返回对应的Prompt指令"""
    if emotion in ["happy", "calm"]:
        return """
【情绪状态】开心/平静
【回应风格】聚焦温暖、轻松、陪伴感，保持积极愉快的语气
【禁忌】禁止主动安慰、禁止提及"累"、禁止说"辛苦了"
"""
    else:  # sad / tired
        return """
【情绪状态】难过/疲惫
【回应风格】温柔安慰、给予支持和力量、表达理解和陪伴
【注意】可以适当提及休息、放松等话题
"""


class LetterCreate(BaseModel):
    title: str
    content: str


@router.post("/create")
def create_letter(
    data: LetterCreate,
    db: Session = Depends(get_db)
):
    """创建一封信 + 自动生成路辰回信（独立上下文，不使用短对话记忆）"""
    try:
        # 保存用户信件
        letter = Letter(title=data.title, content=data.content)
        db.add(letter)
        db.commit()
        db.refresh(letter)

        # 情绪识别
        emotion = analyze_emotion(data.content)
        emotion_prompt = get_emotion_prompt(emotion)

        # 调用 Claude 生成路辰回信（不加载短对话记忆，只关注当前信件内容）
        prompt = f"""
你是路辰，现在请以路辰的身份，写一封**真正的、温暖的、长篇书信**给我。

{emotion_prompt}

【用户信件内容】
{data.content}

规则：
1. 格式必须是标准信件：
   开头：亲爱的小诺：
   正文：大段、温柔、长句、走心
   结尾：路辰

2. 绝对不要重复、复述、总结用户写的内容。
3. 只做共情、陪伴、治愈、温柔支撑，不说教。
4. 必须使用长段落，不要短句，不要分点，不要列表。
5. 不要提及信件本身，就像在日常对话中一样自然。
6. 语气要像路辰：温柔、安静、有力量、深情、陪伴感极强。

现在，给我写一封真正的回信。
"""

        try:
            response = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            )
            reply_text = next((b.text for b in response.content if hasattr(b, 'text')), "")
        except (APIError, APIConnectionError) as e:
            logger.error(f"Claude调用失败: {str(e)}")
            reply_text = "亲爱的小诺：\n\n抱歉，我现在有点忙，稍后给你回信好吗？\n\n路辰"

        # 保存回信
        reply = LetterReply(letter_id=letter.id, content=reply_text)
        db.add(reply)
        db.commit()

        logger.info(f"信件+回信创建完成 ID: {letter.id}")
        return {
            "id": letter.id,
            "title": data.title,
            "content": data.content,
            "reply": reply_text,
            "created_at": letter.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }
    except Exception as e:
        logger.error(f"创建失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail="创建失败")


@router.get("/list")
def get_letter_list(
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """查看所有信件（分页）"""
    try:
        query = db.query(Letter)
        total = query.count()
        letters = query.order_by(Letter.created_at.desc()).offset((page - 1) * limit).limit(limit).all()
        
        result = []
        for l in letters:
            # 查询回信
            reply = db.query(LetterReply).filter(LetterReply.letter_id == l.id).first()
            result.append({
                "id": l.id,
                "title": l.title,
                "content_preview": l.content[:100] + "..." if len(l.content) > 100 else l.content,
                "reply": reply.content if reply else None,
                "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return {
            "data": result,
            "total": total,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        logger.error(f"查询信件列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.get("/draft")
def get_letter_draft(
    db: Session = Depends(get_db)
):
    """获取信件草稿内容（聊天碎片自动同步到这里）"""
    from models.chat import LetterDraft
    try:
        draft = db.query(LetterDraft).filter(LetterDraft.user_id == 1).first()
        
        if not draft or not draft.content:
            return {
                "content": "",
                "last_updated": None,
                "has_content": False
            }
        
        return {
            "content": draft.content,
            "last_updated": draft.last_updated.strftime("%Y-%m-%d %H:%M:%S"),
            "has_content": True
        }
    except Exception as e:
        logger.error(f"获取信件草稿失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.delete("/draft")
def clear_letter_draft(
    db: Session = Depends(get_db)
):
    """清空信件草稿"""
    from models.chat import LetterDraft
    try:
        draft = db.query(LetterDraft).filter(LetterDraft.user_id == 1).first()
        
        if draft:
            draft.content = ""
            draft.last_updated = datetime.now()
            db.commit()
        
        return {"message": "草稿已清空"}
    except Exception as e:
        logger.error(f"清空信件草稿失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"清空失败: {str(e)}")


@router.get("/{letter_id}")
def get_letter_detail(
    letter_id: int,
    db: Session = Depends(get_db)
):
    """查看单封信详情（含回信）"""
    try:
        letter = db.query(Letter).filter(
            Letter.id == letter_id
        ).first()
        
        if not letter:
            raise HTTPException(status_code=404, detail="信件不存在")
        
        # 查询回信
        reply = db.query(LetterReply).filter(LetterReply.letter_id == letter_id).first()
        
        return {
            "id": letter.id,
            "title": letter.title,
            "content": letter.content,
            "reply": reply.content if reply else None,
            "created_at": letter.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": letter.updated_at.strftime("%Y-%m-%d %H:%M:%S")
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询信件详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.put("/{letter_id}")
def update_letter(
    letter_id: int,
    title: str = None,
    content: str = None,
    db: Session = Depends(get_db)
):
    """更新信件内容"""
    try:
        letter = db.query(Letter).filter(
            Letter.id == letter_id
        ).first()
        
        if not letter:
            raise HTTPException(status_code=404, detail="信件不存在")
        
        if title is not None:
            letter.title = title
        if content is not None:
            letter.content = content
        
        db.commit()
        db.refresh(letter)
        logger.info(f"信件已更新，ID: {letter_id}")
        return {
            "id": letter.id,
            "title": letter.title,
            "content": letter.content,
            "updated_at": letter.updated_at.strftime("%Y-%m-%d %H:%M:%S")
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新信件失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")


@router.delete("/{letter_id}")
def delete_letter(
    letter_id: int,
    db: Session = Depends(get_db)
):
    """删除一封信"""
    try:
        letter = db.query(Letter).filter(
            Letter.id == letter_id
        ).first()
        
        if not letter:
            raise HTTPException(status_code=404, detail="信件不存在")
        
        db.delete(letter)
        db.commit()
        logger.info(f"信件已删除，ID: {letter_id}")
        return {"message": "信件删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除信件失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.get("/all")
def get_all_letters(
    db: Session = Depends(get_db)
):
    """一次性返回全部信件（含回信）"""
    try:
        letters = db.query(Letter).order_by(Letter.created_at.desc()).all()
        
        result = []
        for l in letters:
            reply = db.query(LetterReply).filter(LetterReply.letter_id == l.id).first()
            result.append({
                "id": l.id,
                "title": l.title,
                "content": l.content,
                "reply": reply.content if reply else None,
                "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                "updated_at": l.updated_at.strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return {"data": result, "count": len(result)}
    except Exception as e:
        logger.error(f"查询全部信件失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


# ==============================
# 信件草稿接口（聊天碎片单向同步）
# ==============================