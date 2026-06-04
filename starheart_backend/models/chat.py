from sqlalchemy import Column, BigInteger, Enum, Text, DateTime, Boolean, String, Date, Float, Integer
from core.database import Base
from datetime import datetime

# -------------------------- 用户表 --------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False)
    password = Column(String(100), default="")
    avatar_url = Column(String(255), default="")  # 用户头像
    bg_image = Column(String(255), default="")
    use_model = Column(String(30), default="claude")
    system_prompt = Column(Text)
    # 路辰相关设置
    luchen_nickname = Column(String(50), default="路辰")  # 路辰备注名
    luchen_avatar_url = Column(String(255), default="")  # 路辰头像
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

# -------------------------- 用户设置 --------------------------
class UserSetting(Base):
    __tablename__ = "user_settings"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    chat_background = Column(String(255), default="default")
    weather_city = Column(String(100), default="北京")
    weather_lat = Column(Float)
    weather_lon = Column(Float)
    ai_model = Column(String(50), default="claude")
    push_enabled = Column(Boolean, default=True)
    task_reminder_enabled = Column(Boolean, default=True)
    memorial_reminder_enabled = Column(Boolean, default=True)
    period_reminder_enabled = Column(Boolean, default=True)
    sleep_reminder_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

# -------------------------- 信件草稿（聊天碎片同步） --------------------------
class LetterDraft(Base):
    __tablename__ = "letter_drafts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    content = Column(Text, default="")
    last_updated = Column(DateTime, default=datetime.now)
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 聊天记录 --------------------------
class ChatRecord(Base):
    __tablename__ = "chat_records"

    id = Column(BigInteger, primary_key=True, index=True)
    user_id = Column(BigInteger, default=1)
    sender = Column(String(20))
    msg_type = Column(String(20), default="text")
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.now)


# -------------------------- 主动消息记录 --------------------------
class AutoMessage(Base):
    __tablename__ = "auto_messages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 长期记忆 --------------------------
class ChatLongMemory(Base):
    __tablename__ = "chat_long_memory"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    memory_content = Column(Text, nullable=False)
    source_type = Column(Enum("chat", "letter"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 长信件 --------------------------
class LetterRecord(Base):
    __tablename__ = "letter_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    user_content = Column(Text, nullable=False)
    ai_reply = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 睡眠记录 --------------------------
class SleepRecord(Base):
    __tablename__ = "sleep_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    sleep_start = Column(DateTime)
    sleep_end = Column(DateTime)
    sleep_duration = Column(Float)
    quality = Column(Integer, default=3)  # 睡眠质量 1-5
    note = Column(String(255), default="")
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 生理期记录 --------------------------
class PeriodRecord(Base):
    __tablename__ = "period_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date)
    cycle_days = Column(Integer, default=28)
    note = Column(String(255), default="")
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 待办打卡 --------------------------
class TodoCheckin(Base):
    __tablename__ = "todo_checkins"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    todo_title = Column(String(100), nullable=False)
    todo_content = Column(Text)
    plan_date = Column(Date, nullable=False)
    plan_time = Column(String(10))  # 提醒时间 HH:MM
    is_checked = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)  # 排序字段
    remind_sent = Column(Boolean, default=False)  # 是否已发送提醒
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 番茄钟记录 --------------------------
class PomodoroRecord(Base):
    __tablename__ = "pomodoro_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    task_name = Column(String(100), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    duration = Column(Integer)
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 日历事件 --------------------------
class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    event_title = Column(String(100), nullable=False)
    event_content = Column(Text)
    event_time = Column(DateTime, nullable=False)
    is_remind = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 纪念日/倒数日 --------------------------
class MemorialDay(Base):
    __tablename__ = "memorial_days"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    title = Column(String(100), nullable=False)
    target_date = Column(Date, nullable=False)
    is_year_cycle = Column(Boolean, default=True)
    remind_days = Column(Integer, default=3)
    created_at = Column(DateTime, default=datetime.now)

# -------------------------- 扫雷游戏记录 --------------------------
class MinesweeperRecord(Base):
    __tablename__ = "minesweeper_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, default=1)
    cost_seconds = Column(Integer)
    game_result = Column(Enum("win", "lose"))
    created_at = Column(DateTime, default=datetime.now)
    period_reminder_enabled = Column(Boolean, default=True)
    sleep_reminder_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)