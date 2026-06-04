# d:\starheart_code\starheart_backend\api\settings.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from core.database import get_db
from models.chat import UserSetting
from datetime import datetime

router = APIRouter(tags=["设置管理"])


@router.get("/settings")
def get_settings(
    db: Session = Depends(get_db)
):
    """获取用户设置"""
    try:
        setting = db.query(UserSetting).filter(UserSetting.user_id == 1).first()
        
        if not setting:
            # 返回默认设置
            return {
                "chat_background": "default",
                "weather_city": "北京",
                "weather_lat": None,
                "weather_lon": None,
                "ai_model": "claude",
                "push_enabled": True,
                "reminder_enabled": {
                    "task": True,
                    "memorial_day": True,
                    "period": True,
                    "sleep": True
                }
            }
        
        return {
            "chat_background": setting.chat_background,
            "weather_city": setting.weather_city,
            "weather_lat": setting.weather_lat,
            "weather_lon": setting.weather_lon,
            "ai_model": setting.ai_model,
            "push_enabled": setting.push_enabled,
            "reminder_enabled": {
                "task": setting.task_reminder_enabled,
                "memorial_day": setting.memorial_reminder_enabled,
                "period": setting.period_reminder_enabled,
                "sleep": setting.sleep_reminder_enabled
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取设置失败: {str(e)}")


@router.put("/settings")
def update_settings(
    chat_background: str = None,
    weather_city: str = None,
    weather_lat: float = None,
    weather_lon: float = None,
    ai_model: str = None,
    push_enabled: bool = None,
    task_reminder_enabled: bool = None,
    memorial_reminder_enabled: bool = None,
    period_reminder_enabled: bool = None,
    sleep_reminder_enabled: bool = None,
    db: Session = Depends(get_db)
):
    """更新用户设置"""
    try:
        setting = db.query(UserSetting).filter(UserSetting.user_id == 1).first()
        
        if not setting:
            setting = UserSetting(user_id=1)
            db.add(setting)
        
        if chat_background is not None:
            setting.chat_background = chat_background
        if weather_city is not None:
            setting.weather_city = weather_city
        if weather_lat is not None:
            setting.weather_lat = weather_lat
        if weather_lon is not None:
            setting.weather_lon = weather_lon
        if ai_model is not None:
            setting.ai_model = ai_model
        if push_enabled is not None:
            setting.push_enabled = push_enabled
        if task_reminder_enabled is not None:
            setting.task_reminder_enabled = task_reminder_enabled
        if memorial_reminder_enabled is not None:
            setting.memorial_reminder_enabled = memorial_reminder_enabled
        if period_reminder_enabled is not None:
            setting.period_reminder_enabled = period_reminder_enabled
        if sleep_reminder_enabled is not None:
            setting.sleep_reminder_enabled = sleep_reminder_enabled
        
        setting.updated_at = datetime.now()
        db.commit()
        db.refresh(setting)
        
        return {"message": "设置更新成功", "settings": get_settings(db)}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新设置失败: {str(e)}")


@router.get("/settings/app-info")
def get_app_info():
    """获取App信息（版本号、反馈入口等）"""
    return {
        "app_name": "恒星心灵助手",
        "version": "1.0.0",
        "build_number": "100",
        "feedback_email": "support@starheart.com",
        "privacy_policy_url": "https://example.com/privacy",
        "terms_of_service_url": "https://example.com/terms"
    }