from typing import List, Dict
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models.memory import LongTermMemory
from anthropic import Anthropic
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class MemoryService:
    def __init__(self, db: Session, user_id: str):
        self.db = db
        self.user_id = user_id
        # 使用你已有的、能正常运行的 Claude 配置
        self.client = Anthropic(
            api_key=os.getenv("CLAUDE_API_KEY"),
            base_url=os.getenv("CLAUDE_BASE_URL")
        )

    # -------------------------------------------------------------------------
    # 1. 每条消息 → 生成短期记忆
    # -------------------------------------------------------------------------
    def save_short_memory_from_message(self, sender: str, content: str):
        memory = LongTermMemory(
            user_id=self.user_id,
            memory_type="short_term",
            content=f"[{sender}] {content}",
            importance=2
        )
        self.db.add(memory)
        self.db.commit()

    # -------------------------------------------------------------------------
    # 2. 每10条短期 → 合并成长期记忆（真正省Token）
    # -------------------------------------------------------------------------
    def check_and_compress_10_messages(self):
        short_memories = self.db.query(LongTermMemory)\
            .filter(
                LongTermMemory.user_id == self.user_id,
                LongTermMemory.memory_type == "short_term"
            ).all()

        if len(short_memories) >= 10:
            texts = [m.content for m in short_memories]
            summary = self._summarize(texts)

            long_mem = LongTermMemory(
                user_id=self.user_id,
                memory_type="long_term",
                content=summary,
                importance=4
            )
            self.db.add(long_mem)

            # 删除已合并的短期记忆
            for m in short_memories:
                self.db.delete(m)

            self.db.commit()
            return summary
        return None

    # -------------------------------------------------------------------------
    # 3. 每周压缩所有长期记忆 → 终极记忆
    # -------------------------------------------------------------------------
    def weekly_compress_all_long_memory(self):
        week_ago = datetime.now() - timedelta(days=7)
        long_memories = self.db.query(LongTermMemory)\
            .filter(
                LongTermMemory.user_id == self.user_id,
                LongTermMemory.memory_type == "long_term",
                LongTermMemory.created_at <= week_ago
            ).all()

        if not long_memories:
            return

        texts = [m.content for m in long_memories]
        summary = self._summarize(texts, title="【每周深度总结】")

        final_mem = LongTermMemory(
            user_id=self.user_id,
            memory_type="final_weekly",
            content=summary,
            importance=5
        )
        self.db.add(final_mem)
        self.db.commit()
        return summary

    # -------------------------------------------------------------------------
    # 真正的AI总结：极度精简，省Token（用你能跑的模型）
    # -------------------------------------------------------------------------
    def _summarize(self, texts: List[str], title: str = "") -> str:
        try:
            prompt = f"""
请把以下对话内容进行**极度精简总结**，
只保留核心信息、心情、关键事件，
越短越好，不要多余语气，不要换行，适合作为长期记忆：

{" ".join(texts)}

精简总结：
"""

            # 用你项目里已有的、能正常运行的模型
            response = self.client.messages.create(
                model="claude-opus-4-6",
                max_tokens=256,
                messages=[{"role": "user", "content": prompt}]
            )
            summary = response.content[0].text.strip()

            if title:
                return f"{title}{summary}"
            return f"【记忆总结】{summary}"

        except Exception as e:
            print(f"总结失败: {e}")
            # 保底方案：保证不崩溃
            return f"【简短记忆】{texts[0][:100]}..."

    # -------------------------------------------------------------------------
    # 给AI聊天提供记忆上下文（优化版）
    # 排序规则：每周终极记忆（最重要）→ 长期记忆 → 短期记忆（最新闲聊）
    # 限定总长度，规避Token超限
    # -------------------------------------------------------------------------
    def build_memory_context(self, max_tokens: int = 1500):
        """
        优化后的记忆上下文构建
        - 默认 max_tokens 从 3000 降低到 1500
        - 减少各类记忆的数量限制
        - 简化格式，去掉冗余标题
        """
        # 定义各类型记忆的配置：优先级、数量限制（已优化）
        memory_config = [
            {"type": "final_weekly", "limit": 1},   # 每周终极记忆：只取最新1条
            {"type": "long_term", "limit": 3},     # 长期记忆：只取最新3条
            {"type": "short_term", "limit": 5},    # 短期记忆：只取最新5条
        ]

        # 一次查询获取所有需要的记忆，减少数据库查询次数
        all_memory_texts = []
        for config in memory_config:
            memories = self.db.query(LongTermMemory)\
                .filter(
                    LongTermMemory.user_id == self.user_id,
                    LongTermMemory.memory_type == config["type"]
                ).order_by(LongTermMemory.created_at.desc()).limit(config["limit"]).all()
            
            # 按时间顺序排列（最新的在最后）
            memories = list(reversed(memories))
            
            # 简化格式：直接拼接内容，去掉标题和序号
            for m in memories:
                # 进一步精简每条记忆的长度
                content = m.content[:200]  # 每条记忆最多200字符
                all_memory_texts.append(content)

        # 合并所有内容，控制总长度
        token_estimate_ratio = 4  # 粗略估算：1个token约4个字符
        max_chars = max_tokens * token_estimate_ratio
        
        # 使用分号分隔，更紧凑
        full_context = "; ".join(all_memory_texts)
        
        # 如果超长，直接截断
        if len(full_context) > max_chars:
            full_context = full_context[:max_chars - 3] + "..."
        
        return full_context

    # -------------------------------------------------------------------------
    # 查询全量记忆（按类型）
    # -------------------------------------------------------------------------
    def get_all_memories(self, memory_type: str = None):
        try:
            query = self.db.query(LongTermMemory).filter(LongTermMemory.user_id == self.user_id)
            if memory_type:
                query = query.filter(LongTermMemory.memory_type == memory_type)
            return query.order_by(LongTermMemory.created_at.desc()).all()
        except Exception as e:
            print(f"查询记忆失败: {e}")
            return []

    # -------------------------------------------------------------------------
    # 清空指定类型记忆
    # -------------------------------------------------------------------------
    def clear_memories_by_type(self, memory_type: str):
        try:
            memories = self.db.query(LongTermMemory)\
                .filter(
                    LongTermMemory.user_id == self.user_id,
                    LongTermMemory.memory_type == memory_type
                ).all()
            count = len(memories)
            for m in memories:
                self.db.delete(m)
            self.db.commit()
            print(f"✅ 已清空 {count} 条 {memory_type} 记忆")
            return count
        except Exception as e:
            print(f"清空记忆失败: {e}")
            self.db.rollback()
            return 0

    # -------------------------------------------------------------------------
    # 获取记忆统计信息
    # -------------------------------------------------------------------------
    def get_memory_stats(self):
        try:
            stats = {}
            for mem_type in ["short_term", "long_term", "final_weekly"]:
                count = self.db.query(LongTermMemory)\
                    .filter(
                        LongTermMemory.user_id == self.user_id,
                        LongTermMemory.memory_type == mem_type
                    ).count()
                stats[mem_type] = count
            return stats
        except Exception as e:
            print(f"获取记忆统计失败: {e}")
            return {"short_term": 0, "long_term": 0, "final_weekly": 0}