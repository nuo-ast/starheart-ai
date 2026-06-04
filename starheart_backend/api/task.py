from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from core.database import get_db
from models.chat import TodoCheckin
from datetime import datetime, date
import logging

router = APIRouter(tags=["任务管理"])

logger = logging.getLogger(__name__)

# ==============================
# 待办任务接口
# ==============================

class TaskCreate(BaseModel):
    todo_title: str
    todo_content: str = ""
    plan_date: str = None  # "YYYY-MM-DD"
    plan_time: str = None  # "HH:MM"


@router.post("/")
def add_task(
    data: TaskCreate,
    db: Session = Depends(get_db)
):
    """新增待办任务（支持设置提醒时间）"""
    try:
        plan_date_dt = datetime.strptime(data.plan_date, "%Y-%m-%d").date() if data.plan_date else date.today()
        
        # 验证时间格式
        if data.plan_time:
            try:
                datetime.strptime(data.plan_time, "%H:%M")
            except ValueError:
                raise HTTPException(status_code=400, detail="时间格式错误，请使用HH:MM")
        
        # 获取当前最大排序值
        max_sort = db.query(TodoCheckin.sort_order).filter(
            TodoCheckin.user_id == 1
        ).order_by(TodoCheckin.sort_order.desc()).first()
        new_sort = max_sort[0] + 1 if max_sort else 0
        
        task = TodoCheckin(
            user_id=1,
            todo_title=data.todo_title,
            todo_content=data.todo_content,
            plan_date=plan_date_dt,
            plan_time=data.plan_time,
            is_checked=False,
            sort_order=new_sort,
            remind_sent=False
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        
        logger.info(f"待办任务已添加: {data.todo_title}")
        return {
            "id": task.id,
            "todo_title": task.todo_title,
            "todo_content": task.todo_content,
            "plan_date": data.plan_date,
            "plan_time": data.plan_time,
            "is_checked": task.is_checked,
            "sort_order": task.sort_order
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用YYYY-MM-DD")
    except Exception as e:
        logger.error(f"添加待办任务失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")


@router.get("/")
def get_tasks(
    is_checked: bool = None,
    plan_date: str = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """查询待办任务列表"""
    try:
        query = db.query(TodoCheckin).filter(TodoCheckin.user_id == 1)
        
        if is_checked is not None:
            query = query.filter(TodoCheckin.is_checked == is_checked)
        
        if plan_date:
            plan_date_dt = datetime.strptime(plan_date, "%Y-%m-%d").date()
            query = query.filter(TodoCheckin.plan_date == plan_date_dt)
        
        total = query.count()
        tasks = query.order_by(TodoCheckin.sort_order, TodoCheckin.created_at.desc())\
            .offset((page - 1) * limit)\
            .limit(limit)\
            .all()
        
        result = [{
            "id": t.id,
            "todo_title": t.todo_title,
            "todo_content": t.todo_content,
            "plan_date": t.plan_date.strftime("%Y-%m-%d"),
            "plan_time": t.plan_time,
            "is_checked": t.is_checked,
            "sort_order": t.sort_order,
            "remind_sent": t.remind_sent,
            "created_at": t.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for t in tasks]
        
        return {
            "data": result,
            "total": total,
            "page": page,
            "limit": limit
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用YYYY-MM-DD")
    except Exception as e:
        logger.error(f"查询待办任务失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.put("/{task_id}/status")
def toggle_task_status(
    task_id: int,
    is_checked: bool = None,
    db: Session = Depends(get_db)
):
    """切换任务完成状态"""
    try:
        task = db.query(TodoCheckin).filter(
            TodoCheckin.id == task_id,
            TodoCheckin.user_id == 1
        ).first()
        
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        # 如果指定了状态则设置，否则切换
        if is_checked is not None:
            task.is_checked = is_checked
        else:
            task.is_checked = not task.is_checked
        
        db.commit()
        db.refresh(task)
        
        logger.info(f"任务状态已更新，ID: {task_id}, 状态: {task.is_checked}")
        return {"id": task.id, "is_checked": task.is_checked}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新任务状态失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")


@router.put("/{task_id}/move")
def move_task(
    task_id: int,
    direction: str,  # "up" or "down"
    db: Session = Depends(get_db)
):
    """上下移动任务排序"""
    try:
        if direction not in ["up", "down"]:
            raise HTTPException(status_code=400, detail="direction必须是'up'或'down'")
        
        task = db.query(TodoCheckin).filter(
            TodoCheckin.id == task_id,
            TodoCheckin.user_id == 1
        ).first()
        
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        if direction == "up":
            # 找到排序值比当前小的最大任务（上一个）
            swap_task = db.query(TodoCheckin)\
                .filter(
                    TodoCheckin.user_id == 1,
                    TodoCheckin.sort_order < task.sort_order
                )\
                .order_by(TodoCheckin.sort_order.desc())\
                .first()
        else:
            # 找到排序值比当前大的最小任务（下一个）
            swap_task = db.query(TodoCheckin)\
                .filter(
                    TodoCheckin.user_id == 1,
                    TodoCheckin.sort_order > task.sort_order
                )\
                .order_by(TodoCheckin.sort_order)\
                .first()
        
        if swap_task:
            # 交换排序值
            temp_sort = task.sort_order
            task.sort_order = swap_task.sort_order
            swap_task.sort_order = temp_sort
            db.commit()
            logger.info(f"任务 {task_id} 已{direction}移动")
            return {"id": task.id, "sort_order": task.sort_order}
        else:
            return {"message": "已到达边界", "id": task.id, "sort_order": task.sort_order}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"移动任务失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"移动失败: {str(e)}")


@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    """删除待办任务"""
    try:
        task = db.query(TodoCheckin).filter(
            TodoCheckin.id == task_id,
            TodoCheckin.user_id == 1
        ).first()
        
        if not task:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        db.delete(task)
        db.commit()
        logger.info(f"任务已删除，ID: {task_id}")
        return {"message": "任务删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除任务失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")