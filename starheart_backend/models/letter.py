from sqlalchemy import Column, Integer, Text, DateTime, String
from datetime import datetime
from core.database import Base

class Letter(Base):
    __tablename__ = "letters"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, default=1)  # 固定单用户
    title = Column(String(100))  # 标题
    content = Column(Text)  # 内容
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class LetterReply(Base):
    __tablename__ = "letter_replies"

    id = Column(Integer, primary_key=True, index=True)
    letter_id = Column(Integer, index=True, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)