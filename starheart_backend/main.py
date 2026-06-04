from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from api import chat, letter, user, memorial, health, task, game, auto_message, settings
from core.database import create_tables
import os
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# 初始化定时调度器
scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. 启动时建表（保留）
    create_tables()

    # 2. 启动定时任务：每周一 00:00 压缩记忆
    try:
        from api.chat import compress_long_memory_weekly
        if not scheduler.running:
            scheduler.add_job(
                compress_long_memory_weekly,
                trigger="cron",
                day_of_week=0,  # 每周一
                hour=0,
                minute=0
            )
            print("⏰ 每周记忆压缩定时任务已启动！")
    except Exception as e:
        print(f"⚠️ 记忆压缩任务启动异常: {e}")

    # 3. 启动主动消息定时任务：每分钟检查一次
    try:
        from services.auto_message_service import check_and_send_auto_message
        scheduler.add_job(
            check_and_send_auto_message,
            trigger="interval",
            minutes=1
        )
        print("💬 主动消息定时任务已启动！")
    except Exception as e:
        print(f"⚠️ 主动消息任务启动异常: {e}")

    yield

    # 关闭时停止调度器（保留）
    if scheduler.running:
        scheduler.shutdown()

app = FastAPI(
    title="恒星心灵助手",
    version="1.0",
    lifespan=lifespan
)

# -----------------------
# 请求日志中间件
# -----------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    import json
    logger = logging.getLogger(__name__)
    
    # 记录睡眠请求
    if request.method == "POST" and "/api/health/sleep" in str(request.url):
        try:
            body = await request.body()
            logger.info(f"睡眠请求原始数据: {body.decode('utf-8')}")
            logger.info(f"Content-Type: {request.headers.get('content-type')}")
        except Exception as e:
            logger.error(f"读取请求体失败: {e}")
    
    # 记录头像上传请求
    if request.method == "POST" and "/avatar/upload" in str(request.url):
        try:
            logger.info(f"头像上传请求 URL: {request.url}")
            logger.info(f"Content-Type: {request.headers.get('content-type')}")
            logger.info(f"请求头: {dict(request.headers)}")
        except Exception as e:
            logger.error(f"读取头像请求失败: {e}")
    
    response = await call_next(request)
    return response

# -----------------------
# 跨域（保留）
# -----------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------
# 静态文件（保留）
# -----------------------
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# -----------------------
# 路由（全部保留）
# -----------------------
app.include_router(user.router, prefix="/api/user")
app.include_router(chat.router, prefix="/api/chat")
app.include_router(letter.router, prefix="/api/letter")
app.include_router(memorial.router, prefix="/api/memorial")
app.include_router(health.router, prefix="/api/health")
app.include_router(task.router, prefix="/api/task")
app.include_router(game.router, prefix="/api/game")
app.include_router(settings.router, prefix="/api")
app.include_router(auto_message.router)

# -----------------------
# 首页（保留）
# -----------------------
@app.get("/")
def home():
    return {"status": "ok", "msg": "恒星心灵助手后端已成功运行"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)