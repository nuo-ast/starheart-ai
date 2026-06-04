# core/llm.py
from openai import OpenAI
from dotenv import load_dotenv
import os

# 加载 .env 配置
load_dotenv()

# 读取你现有的 Claude 中转配置
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY")
CLAUDE_BASE_URL = os.getenv("CLAUDE_BASE_URL")

# 初始化客户端，用你的中转地址
client = OpenAI(
    api_key=CLAUDE_API_KEY,
    base_url=CLAUDE_BASE_URL
)

def call_llm(prompt: str, model: str = "claude-3-sonnet-20240229") -> str:
    """
    通用 LLM 调用函数，适配你的 Claude 中转 API
    """
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content.strip()

# 专门给记忆摘要用的函数（memory_service 直接调用）
def call_llm_for_summary(text: str) -> str:
    """
    把对话内容压缩成简洁的长期记忆摘要
    """
    prompt = f"""请把下面的对话内容压缩成一段简洁、连贯、适合长期记忆的摘要：
{text}
摘要："""
    return call_llm(prompt)

llm_client = client