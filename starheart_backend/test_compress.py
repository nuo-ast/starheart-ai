from core.database import SessionLocal
from services.memory_service import MemoryService

db = SessionLocal()
memory_svc = MemoryService(db, "1")

# 手动触发合并
summary = memory_svc.check_and_compress_10_messages()
print("合并结果：", summary)

db.close()