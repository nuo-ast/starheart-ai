from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from sqlalchemy.orm import Session
from core.database import get_db
from models.chat import User
from datetime import datetime
import os
import base64

router = APIRouter(tags=["用户"])

# 确保头像目录存在
os.makedirs("static/avatars", exist_ok=True)


@router.get("/profile")
def get_user_profile(db: Session = Depends(get_db)):
    """获取用户资料（含路辰设置）"""
    try:
        user = db.query(User).filter(User.id == 1).first()
        
        if not user:
            # 返回默认设置
            return {
                "username": "小诺",
                "avatar_url": "",
                "luchen_nickname": "路辰",
                "luchen_avatar_url": ""
            }
        
        return {
            "username": user.username,
            "avatar_url": user.avatar_url,
            "luchen_nickname": user.luchen_nickname or "路辰",
            "luchen_avatar_url": user.luchen_avatar_url
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取资料失败: {str(e)}")


@router.put("/profile")
def update_user_profile(
    username: str = None,
    luchen_nickname: str = None,
    db: Session = Depends(get_db)
):
    """更新用户资料和路辰设置"""
    try:
        user = db.query(User).filter(User.id == 1).first()
        
        if not user:
            user = User(id=1, username="小诺")
            db.add(user)
        
        if username:
            user.username = username
        if luchen_nickname:
            user.luchen_nickname = luchen_nickname
        
        user.updated_at = datetime.now()
        db.commit()
        db.refresh(user)
        
        return {
            "message": "资料更新成功",
            "username": user.username,
            "luchen_nickname": user.luchen_nickname
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")


@router.post("/avatar/upload")
def upload_user_avatar(
    avatar: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传用户头像"""
    try:
        # 验证图片格式
        content_type = avatar.content_type
        if content_type not in ["image/png", "image/jpeg", "image/jpg", "image/webp"]:
            raise HTTPException(status_code=400, detail=f"不支持的图片格式: {content_type}")
        
        # 读取图片内容
        image_content = avatar.file.read()
        
        # 保存到static目录
        image_format = content_type.split("/")[1]
        image_filename = f"user_avatar_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{image_format}"
        image_path = f"static/avatars/{image_filename}"
        
        with open(image_path, "wb") as f:
            f.write(image_content)
        
        # 更新数据库
        user = db.query(User).filter(User.id == 1).first()
        if not user:
            user = User(id=1, username="小诺")
            db.add(user)
        
        user.avatar_url = f"/static/avatars/{image_filename}"
        user.updated_at = datetime.now()
        db.commit()
        
        return {
            "message": "头像上传成功",
            "avatar_url": user.avatar_url
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.post("/luchen/avatar/upload")
def upload_luchen_avatar(
    avatar: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传路辰头像"""
    try:
        # 验证图片格式
        content_type = avatar.content_type
        if content_type not in ["image/png", "image/jpeg", "image/jpg", "image/webp"]:
            raise HTTPException(status_code=400, detail=f"不支持的图片格式: {content_type}")
        
        # 读取图片内容
        image_content = avatar.file.read()
        
        # 保存到static目录
        image_format = content_type.split("/")[1]
        image_filename = f"luchen_avatar_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{image_format}"
        image_path = f"static/avatars/{image_filename}"
        
        with open(image_path, "wb") as f:
            f.write(image_content)
        
        # 更新数据库
        user = db.query(User).filter(User.id == 1).first()
        if not user:
            user = User(id=1, username="小诺")
            db.add(user)
        
        user.luchen_avatar_url = f"/static/avatars/{image_filename}"
        user.updated_at = datetime.now()
        db.commit()
        
        return {
            "message": "路辰头像上传成功",
            "luchen_avatar_url": user.luchen_avatar_url
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")