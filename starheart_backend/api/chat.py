from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, File, UploadFile
from sqlalchemy.orm import Session
from core.database import get_db
from anthropic import Anthropic, APIError, APIConnectionError, RateLimitError
import os
import logging
import base64
from datetime import datetime, date, timedelta
from dotenv import load_dotenv

# 你的新记忆服务（已完美实现三层记忆）
from services.memory_service import MemoryService

load_dotenv()
router = APIRouter(tags=["chat"])

client = Anthropic(
    api_key=os.getenv("CLAUDE_API_KEY"),
    base_url=os.getenv("CLAUDE_BASE_URL")
)

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ------------------------------
# 读取人设
# ------------------------------
def load_system_prompt():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    prompt_path = os.path.join(root_dir, "api", "system_prompt.txt")
    try:
        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except:
        return ""


# ------------------------------
# 获取近期提醒事项（主动提醒数据）
# ------------------------------
def get_reminder_context(db: Session):
    """获取近期需要提醒的事项，用于聊天上下文"""
    from models.chat import MemorialDay, PeriodRecord, TodoCheckin, SleepRecord
    
    today = date.today()
    reminder_items = []
    
    # 1. 纪念日提醒（提前remind_days天）
    memorials = db.query(MemorialDay).filter(MemorialDay.user_id == 1).all()
    for m in memorials:
        if m.is_year_cycle:
            this_year_target = date(today.year, m.target_date.month, m.target_date.day)
            if this_year_target < today:
                next_target = date(today.year + 1, m.target_date.month, m.target_date.day)
            else:
                next_target = this_year_target
        else:
            next_target = m.target_date
        
        days_until = (next_target - today).days
        # 提前remind_days天提醒
        if 0 <= days_until <= m.remind_days:
            reminder_items.append(f"纪念日「{m.title}」还有{days_until}天")
    
    # 2. 生理周期提醒（预测日期临近）
    periods = db.query(PeriodRecord)\
        .filter(PeriodRecord.user_id == 1)\
        .order_by(PeriodRecord.start_date.desc())\
        .limit(3)\
        .all()
    if periods:
        avg_cycle = round(sum(p.cycle_days for p in periods) / len(periods))
        last_start = periods[0].start_date
        next_period = last_start + timedelta(days=avg_cycle)
        days_until_period = (next_period - today).days
        if 0 <= days_until_period <= 7:
            reminder_items.append(f"预计生理期还有{days_until_period}天到来")
    
    # 3. 待办任务提醒（今天和未来3天）
    tasks = db.query(TodoCheckin)\
        .filter(
            TodoCheckin.user_id == 1,
            TodoCheckin.is_checked == False,
            TodoCheckin.plan_date >= today,
            TodoCheckin.plan_date <= today + timedelta(days=3)
        )\
        .all()
    for task in tasks:
        days_until = (task.plan_date - today).days
        if days_until == 0:
            reminder_items.append(f"今日待办：{task.todo_title}")
        elif days_until == 1:
            reminder_items.append(f"明日待办：{task.todo_title}")
        else:
            reminder_items.append(f"{days_until}天后待办：{task.todo_title}")
    
    # 4. 睡眠作息提示（基于最近睡眠数据）
    recent_sleep = db.query(SleepRecord)\
        .filter(
            SleepRecord.user_id == 1,
            SleepRecord.sleep_start >= today - timedelta(days=7)
        )\
        .all()
    if recent_sleep:
        avg_duration = sum(r.sleep_duration for r in recent_sleep) / len(recent_sleep)
        if avg_duration < 7:
            reminder_items.append(f"近一周平均睡眠{avg_duration:.1f}小时，记得早点休息哦")
        elif avg_duration >= 9:
            reminder_items.append(f"近一周平均睡眠{avg_duration:.1f}小时，睡眠充足，继续保持")
    
    return reminder_items


# ------------------------------
# 发送图片消息接口（图片识别）
# ------------------------------
@router.post("/send_image")
def send_image_message(
    image: UploadFile = File(...),
    content: str = "",
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db)
):
    """发送图片消息，AI会识别图片内容并给出回应"""
    from models.chat import ChatRecord

    user_id = "1"

    try:
        # 1. 读取图片并编码为base64
        image_content = image.file.read()
        image_base64 = base64.b64encode(image_content).decode('utf-8')
        
        # 获取图片格式
        content_type = image.content_type
        if content_type == "image/png":
            image_format = "png"
        elif content_type == "image/jpeg" or content_type == "image/jpg":
            image_format = "jpeg"
        elif content_type == "image/webp":
            image_format = "webp"
        else:
            raise HTTPException(status_code=400, detail=f"不支持的图片格式: {content_type}")

        # 2. 保存用户消息（图片路径或base64缩略）
        try:
            # 保存图片到static目录
            os.makedirs("static/images", exist_ok=True)
            image_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.{image_format}"
            image_path = f"static/images/{image_filename}"
            with open(image_path, "wb") as f:
                f.write(image_content)
            
            # 保存消息记录
            user_msg = ChatRecord(
                user_id=1, 
                sender="user", 
                msg_type="image", 
                content=f"/static/images/{image_filename}"
            )
            db.add(user_msg)
            db.commit()
            logger.info(f"用户图片消息已保存: {image_path}")
        except Exception as e:
            logger.error(f"保存用户图片消息失败: {str(e)}")
            db.rollback()

        # 3. 构建图片消息内容
        system = load_system_prompt()
        
        # 获取记忆上下文
        memory_svc = MemoryService(db, user_id)
        memory_context = memory_svc.build_memory_context()
        
        # 获取提醒上下文
        reminders = get_reminder_context(db)
        reminder_context = "\n".join(reminders) if reminders else ""

        # 4. 调用Claude进行图片识别
        try:
            # 图片内容
            image_message = {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": content_type,
                    "data": image_base64
                }
            }
            
            # 文本提示（如果用户有附带文字）
            text_content = f""
            """{system}

【记忆上下文】
{memory_context}

【近期提醒】
{reminder_context}

我发送了一张图片，{content if content else "请帮我看看这是什么"}
"""

            response = client.messages.create(
                model="claude-3-opus-20240229",
                max_tokens=1024,
                messages=[{
                    "role": "user", 
                    "content": [image_message, text_content]
                }]
            )
            
            ai_reply = next((b.text for b in response.content if hasattr(b, 'text')), "")
            logger.info(f"图片识别完成，AI回复: {ai_reply[:50]}...")
        except (APIError, APIConnectionError, RateLimitError) as e:
            logger.error(f"图片识别失败: {str(e)}")
            ai_reply = "抱歉，图片识别服务暂时不可用，稍后再试好吗？"
        except Exception as e:
            logger.error(f"图片识别未知错误: {str(e)}")
            ai_reply = "抱歉，无法识别这张图片，请重试。"

        # 5. 保存AI回复
        try:
            ai_msg = ChatRecord(user_id=1, sender="ai", msg_type="text", content=ai_reply)
            db.add(ai_msg)
            db.commit()
        except Exception as e:
            logger.error(f"保存AI回复失败: {str(e)}")
            db.rollback()

        # 6. 保存到记忆
        try:
            image_desc = f"[图片] {ai_reply[:30]}..." if ai_reply else "[图片]"
            memory_svc.save_short_memory_from_message("user", image_desc)
            memory_svc.save_short_memory_from_message("assistant", ai_reply)
            memory_svc.check_and_compress_10_messages()
        except Exception as e:
            logger.error(f"保存图片消息到记忆失败: {str(e)}")

        return {
            "user": {"type": "image", "path": f"/static/images/{image_filename}"},
            "reply": ai_reply,
            "status": "✅ 图片识别完成"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"图片消息接口异常: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服务异常: {str(e)}")


# ------------------------------
# 聊天碎片同步到信件草稿
# ------------------------------
def sync_chat_to_letter_draft(db: Session, user_id: int, content: str):
    """将聊天消息同步到信件草稿（单向同步）"""
    from models.chat import LetterDraft
    try:
        # 获取现有草稿
        draft = db.query(LetterDraft).filter(LetterDraft.user_id == user_id).first()
        
        if not draft:
            draft = LetterDraft(user_id=user_id)
            db.add(draft)
        
        # 添加新内容（带时间戳）
        timestamp = datetime.now().strftime("%m-%d %H:%M")
        draft.content = f"{draft.content}\n\n[{timestamp}] {content}" if draft.content else f"[{timestamp}] {content}"
        draft.last_updated = datetime.now()
        
        db.commit()
        logger.debug(f"聊天碎片已同步到信件草稿")
    except Exception as e:
        logger.error(f"同步聊天碎片到信件草稿失败: {str(e)}")
        db.rollback()


# ------------------------------
# 聊天接口（完整三层记忆，带异常捕获）
# ------------------------------
@router.post("/send")
def send_message(
    content: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    from models.chat import ChatRecord

    user_id = "1"

    try:
        # 1. 保存用户消息
        try:
            user_msg = ChatRecord(user_id=1, sender="user", msg_type="text", content=content)
            db.add(user_msg)
            db.commit()
            logger.info(f"用户消息已保存: {content[:50]}...")
        except Exception as e:
            logger.error(f"保存用户消息失败: {str(e)}")
            db.rollback()
        
        # 🔥 规则：聊天碎片单向同步到信件草稿
        try:
            sync_chat_to_letter_draft(db, 1, content)
        except Exception as e:
            logger.error(f"同步到信件草稿失败: {str(e)}")

        # ==============================
        # 记忆服务初始化
        # ==============================
        memory_svc = MemoryService(db, user_id)

        # 🔥 规则1：每条消息 → 保存短期记忆
        try:
            memory_svc.save_short_memory_from_message("user", content)
            logger.debug("短期记忆已保存")
        except Exception as e:
            logger.error(f"保存短期记忆失败: {str(e)}")

        # 🔥 规则2：每10条短期 → 合并成长期记忆（自动检查）
        try:
            memory_svc.check_and_compress_10_messages()
            logger.debug("已检查短期记忆合并")
        except Exception as e:
            logger.error(f"短期记忆合并失败: {str(e)}")

        # 🔥 规则3：每周压缩长期记忆（后台异步执行）
        background_tasks.add_task(memory_svc.weekly_compress_all_long_memory)

        # 获取所有记忆上下文（短期+长期+每周总结）
        try:
            memory_context = memory_svc.build_memory_context()
            logger.info(f"记忆上下文构建完成，长度: {len(memory_context)}字符")
        except Exception as e:
            logger.error(f"构建记忆上下文失败: {str(e)}")
            memory_context = ""

        # 获取提醒上下文（健康/任务/纪念日）
        try:
            reminders = get_reminder_context(db)
            reminder_context = "\n".join(reminders) if reminders else ""
            logger.info(f"提醒上下文构建完成，共{len(reminders)}条提醒")
        except Exception as e:
            logger.error(f"构建提醒上下文失败: {str(e)}")
            reminder_context = ""

        # ------------------------------
        # 拼接 Prompt
        # ------------------------------
        system = load_system_prompt()
        
        prompt = f"""
{system}

【记忆上下文】
{memory_context}

【近期提醒】
{reminder_context}

我：{content}
路辰：
"""

        # ------------------------------
        # 调用 Claude（带异常捕获）
        # ------------------------------
        try:
            response = client.messages.create(
                model="claude-opus-4-6",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}]
            )
            ai_reply = next((b.text for b in response.content if hasattr(b, 'text')), "")
        except (APIError, APIConnectionError, RateLimitError) as e:
            logger.error(f"模型调用失败: {str(e)}")
            ai_reply = "抱歉，我现在有点忙，稍后再聊好吗？"
        except Exception as e:
            logger.error(f"模型调用未知错误: {str(e)}")
            ai_reply = "抱歉，服务暂时不可用，请稍后重试。"

        # 保存AI回复
        ai_msg_id = 0
        try:
            ai_msg = ChatRecord(user_id=1, sender="ai", msg_type="text", content=ai_reply)
            db.add(ai_msg)
            db.commit()
            ai_msg_id = ai_msg.id  # 获取保存后的ID
        except Exception as e:
            logger.error(f"保存AI回复失败: {str(e)}")
            db.rollback()

        # 🔥 AI回复也存短期记忆
        try:
            memory_svc.save_short_memory_from_message("assistant", ai_reply)
            memory_svc.check_and_compress_10_messages()
        except Exception as e:
            logger.error(f"保存AI回复到记忆失败: {str(e)}")

        return {
            "user": content,
            "reply": ai_reply,
            "ai_msg_id": ai_msg_id,  # 返回AI消息ID
            "status": "✅ 聊天完成",
            "memory_status": "记忆系统已运行",
            "context_length": len(memory_context),
            "reminder_count": len(reminders) if 'reminders' in locals() else 0
        }

    except Exception as e:
        logger.error(f"聊天接口异常: {str(e)}")
        raise HTTPException(status_code=500, detail=f"服务异常: {str(e)}")


# ------------------------------
# 每周定时任务：全局压缩记忆
# ------------------------------
def compress_long_memory_weekly():
    from core.database import SessionLocal
    db = SessionLocal()
    try:
        logger.info("🚀 开始执行每周记忆压缩任务...")
        memory_svc = MemoryService(db, user_id="1")
        result = memory_svc.weekly_compress_all_long_memory()
        logger.info(f"✅ 每周长期记忆压缩完成，结果: {result[:50] if result else '无数据需要压缩'}")
    except Exception as e:
        logger.error(f"❌ 每周压缩失败: {str(e)}")
    finally:
        db.close()


# ==============================
# 主动消息轮询接口（供前端短轮询使用）
# ==============================

@router.get("/poll")
def poll_new_messages(
    last_time: str = None,  # 前端上次查询的时间戳，格式: "YYYY-MM-DD HH:MM:SS"
    db: Session = Depends(get_db)
):
    """短轮询接口：查询自上次查询以来的新消息"""
    from models.chat import ChatRecord
    
    try:
        # 解析上次查询时间
        if last_time:
            try:
                last_datetime = datetime.strptime(last_time, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                raise HTTPException(status_code=400, detail="时间格式错误，应为: YYYY-MM-DD HH:MM:SS")
        else:
            # 如果没有传last_time，返回最近1分钟内的消息
            last_datetime = datetime.now() - timedelta(minutes=1)
        
        # 查询新路辰消息（sender="ai" 且在last_time之后）
        new_messages = db.query(ChatRecord)\
            .filter(
                ChatRecord.user_id == 1,
                ChatRecord.sender == "ai",
                ChatRecord.created_at > last_datetime
            )\
            .order_by(ChatRecord.created_at)\
            .all()
        
        result = [{"id": m.id,"content": m.content,"sender": m.sender,"created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S")} for m in new_messages]
        
        # 查询数据库中最新消息的时间（无论是否有新消息）
        latest_msg = db.query(ChatRecord).filter(ChatRecord.user_id == 1, ChatRecord.sender == "ai").order_by(ChatRecord.created_at.desc()).first()
        
        latest_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if latest_msg:
            latest_time = latest_msg.created_at.strftime("%Y-%m-%d %H:%M:%S")
        
        return {"has_new": len(result) > 0,"messages": result,"current_time": latest_time}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"轮询消息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"轮询失败: {str(e)}")


# ==============================
# 记忆管理接口（自用调试）
# ==============================

@router.get("/memories")
def get_all_memories(
    memory_type: str = None,
    db: Session = Depends(get_db)
):
    """查询全量记忆（支持按类型筛选：short_term/long_term/final_weekly）"""
    try:
        memory_svc = MemoryService(db, user_id="1")
        memories = memory_svc.get_all_memories(memory_type)
        result = [{
            "id": m.id,
            "type": m.memory_type,
            "content": m.content,
            "importance": m.importance,
            "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for m in memories]
        return {"data": result, "count": len(result)}
    except Exception as e:
        logger.error(f"查询记忆失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.delete("/memories")
def clear_memories(
    memory_type: str,
    db: Session = Depends(get_db)
):
    """一键清空指定类型记忆（short_term/long_term/final_weekly/all）"""
    valid_types = ["short_term", "long_term", "final_weekly", "all"]
    if memory_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"无效的记忆类型，可选: {valid_types}")
    
    try:
        memory_svc = MemoryService(db, user_id="1")
        
        if memory_type == "all":
            # 清空所有类型记忆
            total_count = 0
            for mem_type in ["short_term", "long_term", "final_weekly"]:
                count = memory_svc.clear_memories_by_type(mem_type)
                total_count += count
            logger.info(f"已清空所有记忆，共 {total_count} 条")
            return {"message": f"已成功清空所有记忆，共 {total_count} 条"}
        else:
            count = memory_svc.clear_memories_by_type(memory_type)
            logger.info(f"已清空 {count} 条 {memory_type} 记忆")
            return {"message": f"已成功清空 {count} 条{memory_type}类型记忆"}
    except Exception as e:
        logger.error(f"清空记忆失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"清空失败: {str(e)}")


@router.get("/memories/stats")
def get_memory_stats(
    db: Session = Depends(get_db)
):
    """获取记忆统计信息"""
    try:
        memory_svc = MemoryService(db, user_id="1")
        stats = memory_svc.get_memory_stats()
        return {
            "short_term_count": stats.get("short_term", 0),
            "long_term_count": stats.get("long_term", 0),
            "final_weekly_count": stats.get("final_weekly", 0)
        }
    except Exception as e:
        logger.error(f"获取记忆统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.get("/history")
def get_chat_history(
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """获取聊天历史记录"""
    try:
        from models.chat import ChatRecord
        
        query = db.query(ChatRecord).filter(
            ChatRecord.user_id == 1
        ).order_by(ChatRecord.created_at.desc())
        
        total = query.count()
        records = query.offset((page - 1) * limit).limit(limit).all()
        
        result = [{
            "id": r.id,
            "sender": r.sender,
            "msg_type": r.msg_type,
            "content": r.content,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for r in records]
        
        return {
            "data": result,
            "total": total,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        logger.error(f"获取聊天历史失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")