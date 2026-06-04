# schemas/memory.py
from pydantic import BaseModel
from datetime import datetime

class MemoryOut(BaseModel):
    id: int
    user_id: str
    memory_type: str
    content: str
    importance: int
    created_at: datetime

    class Config:
        orm_mode = True