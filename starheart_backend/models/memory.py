# models/memory.py
from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime
from core.database import Base

class LongTermMemory(Base):
    __tablename__ = "long_term_memory"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), index=True)  # 我帮你加上，必须要！
    memory_type = Column(String(50))  # habit, preference, mood, study, health
    content = Column(Text)
    importance = Column(Integer, default=3)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)