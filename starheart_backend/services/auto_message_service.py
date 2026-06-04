from datetime import datetime, time, timedelta, date
from sqlalchemy.orm import Session
from models.chat import ChatRecord, AutoMessage, MemorialDay, PeriodRecord, TodoCheckin, SleepRecord
from anthropic import Anthropic
import os
from dotenv import load_dotenv
import random
import logging

load_dotenv()
logger = logging.getLogger(__name__)

class AutoMessageService:
    def __init__(self, db: Session):
        self.db = db
        self.client = Anthropic(
            api_key=os.getenv("CLAUDE_API_KEY"),
            base_url=os.getenv("CLAUDE_BASE_URL")
        )

        # 话题灵感词库（供AI自由发挥）
        self.topics = [
            "天气", "心情", "工作", "学习", "美食", "旅行", "电影", "音乐",
            "书籍", "宠物", "梦想", "回忆", "未来", "星空", "月亮", "季节",
            "云朵", "咖啡", "甜点", "阳光", "微风", "雨天", "黄昏", "夜晚",
            "花香", "落叶", "雪花", "彩虹", "萤火虫", "风铃", "海浪"
        ]

        # 时间场景问候模板（备用）
        self.time_greetings = {
            "morning": [
                "早安，昨晚睡得好吗？",
                "早上好，今天想吃什么早餐？",
                "早安呀，新的一天开始了 ^^",
                "早晨好，记得喝杯温水",
                "早安，今天也要元气满满"
            ],
            "noon": [
                "中午好，吃饭了吗？",
                "午休时间，记得休息一下",
                "中午好，今天午餐吃什么？",
                "午安，适当活动一下身体",
                "中午好，外面天气怎么样？"
            ],
            "afternoon": [
                "下午好，工作累了吗？",
                "下午好，要不要来杯咖啡？",
                "下午好，今天过得顺利吗？",
                "下午好，记得起来走动走动",
                "下午好，窗外的阳光很温暖"
            ],
            "evening": [
                "晚上好，今天过得怎么样？",
                "晚上好，准备吃晚饭了吗？",
                "晚上好，要不要一起散散步？",
                "晚上好，今天有什么开心的事吗？",
                "晚上好，外面的晚风很舒服"
            ],
            "night": [
                "夜深了，早点休息吧",
                "晚安，明天见",
                "夜深了，记得盖好被子",
                "晚安，做个好梦",
                "夜深了，放下手机休息吧"
            ]
        }

        # 特殊节日祝福
        self.holidays = {
            (1, 1): "新年",
            (2, 14): "情人节",
            (5, 1): "劳动节",
            (5, 20): "520",
            (6, 1): "儿童节",
            (7, 7): "七夕节",
            (9, 10): "教师节",
            (10, 1): "国庆节",
            (12, 25): "圣诞节"
        }

    def load_system_prompt(self):
        """加载路辰人设"""
        root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        prompt_path = os.path.join(root_dir, "api", "system_prompt.txt")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read().strip()
        except:
            return ""

    def is_daytime(self):
        """判断是否在活跃时段（早上8点到晚上20点）"""
        now = datetime.now().time()
        return time(8, 0) <= now <= time(20, 0)

    def get_time_context(self):
        """获取当前时间场景"""
        now = datetime.now().time()
        if time(6, 0) <= now < time(12, 0):
            return "morning", "早晨"
        elif time(12, 0) <= now < time(14, 0):
            return "noon", "中午"
        elif time(14, 0) <= now < time(18, 0):
            return "afternoon", "下午"
        elif time(18, 0) <= now < time(22, 0):
            return "evening", "晚上"
        else:
            return "night", "深夜"

    def get_last_message_time(self):
        last_msg = self.db.query(ChatRecord)\
            .filter(ChatRecord.user_id == 1)\
            .order_by(ChatRecord.created_at.desc())\
            .first()
        return last_msg.created_at if last_msg else None

    def get_last_auto_message_time(self):
        last_auto = self.db.query(AutoMessage)\
            .filter(AutoMessage.user_id == 1)\
            .order_by(AutoMessage.created_at.desc())\
            .first()
        return last_auto.created_at if last_auto else None

    def should_send_auto_message(self, min_hours: int = 2):
        if not self.is_daytime():
            return False

        last_msg_time = self.get_last_message_time()
        if not last_msg_time:
            return False

        now = datetime.now()
        time_since_last = (now - last_msg_time).total_seconds() / 3600
        if time_since_last < min_hours:
            return False

        last_auto_time = self.get_last_auto_message_time()
        if last_auto_time:
            time_since_auto = (now - last_auto_time).total_seconds() / 3600
            if time_since_auto < 1:
                return False

        return True

    def get_reminder_info(self):
        """获取提醒事项（纪念日、生理周期、待办任务）"""
        now = datetime.now()
        today = now.date()
        reminder_info = []

        # 纪念日提醒
        memorials = self.db.query(MemorialDay).filter(MemorialDay.user_id == 1).all()
        for m in memorials:
            if m.is_year_cycle:
                # 计算今年的纪念日日期
                this_year_target = date(today.year, m.target_date.month, m.target_date.day)
                if this_year_target >= today:
                    # 今年的纪念日还没到，计算到今年的天数
                    days_until = (this_year_target - today).days
                    if 1 <= days_until <= 7:
                        reminder_info.append(f"纪念日「{m.title}」还有{days_until}天")
                else:
                    # 今年的纪念日已经过了，计算已经过去的天数
                    days_passed = (today - this_year_target).days
                    if 1 <= days_passed <= 7:
                        reminder_info.append(f"纪念日「{m.title}」已经过去{days_passed}天了")
            else:
                target = m.target_date
                days_until = (target - today).days
                if 1 <= days_until <= 7:
                    reminder_info.append(f"纪念日「{m.title}」还有{days_until}天")

        # 生理周期提醒
        periods = self.db.query(PeriodRecord)\
            .filter(PeriodRecord.user_id == 1)\
            .order_by(PeriodRecord.start_date.desc())\
            .limit(3)\
            .all()
        if periods:
            avg_cycle = round(sum(p.cycle_days for p in periods) / len(periods))
            last_start = periods[0].start_date
            next_period = last_start + timedelta(days=avg_cycle)
            days_until = (next_period - today).days
            if 0 <= days_until <= 5:
                reminder_info.append(f"生理期还有{days_until}天")

        # 待办任务提醒
        tasks = self.db.query(TodoCheckin)\
            .filter(
                TodoCheckin.user_id == 1,
                TodoCheckin.is_checked == False,
                TodoCheckin.plan_date == today
            ).all()
        if tasks:
            reminder_info.append(f"今天有{len(tasks)}个待办任务")

        return reminder_info

    def get_care_context(self):
        """获取情感关怀信息（睡眠、健康状态）"""
        today = date.today()
        care_context = []

        # 睡眠关怀
        recent_sleep = self.db.query(SleepRecord)\
            .filter(SleepRecord.user_id == 1,
                    SleepRecord.sleep_start >= today - timedelta(days=3)).all()
        if recent_sleep:
            avg = sum(r.sleep_duration for r in recent_sleep) / len(recent_sleep)
            if avg < 6:
                care_context.append("睡眠不足，需要多休息")
            elif avg < 7:
                care_context.append("最近睡眠有点少")
            elif avg >= 9:
                care_context.append("睡眠充足，状态很好")

        # 生理期关怀
        periods = self.db.query(PeriodRecord)\
            .filter(PeriodRecord.user_id == 1)\
            .order_by(PeriodRecord.start_date.desc())\
            .limit(3).all()
        if periods:
            avg_cycle = round(sum(p.cycle_days for p in periods) / len(periods))
            next_period = periods[0].start_date + timedelta(days=avg_cycle)
            days_until = (next_period - today).days
            if days_until <= 2:
                care_context.append("生理期即将到来，注意保暖")

        return care_context

    def get_user_interests(self):
        """从记忆中提取用户兴趣"""
        try:
            from services.memory_service import MemoryService
            memory_svc = MemoryService(self.db, user_id="1")
            memories = memory_svc.get_all_memories()

            interests = []
            keywords = ["喜欢", "想", "想去", "想看", "想学", "爱", "梦想", "期待"]

            for mem in memories[:15]:  # 取最近15条记忆
                for kw in keywords:
                    if kw in mem.content:
                        idx = mem.content.find(kw)
                        interest = mem.content[idx:idx+40]
                        # 清理多余内容
                        interest = interest.replace("\n", " ").replace("\r", " ")
                        interests.append(interest.strip())
            
            # 去重并返回前3个
            unique_interests = []
            seen = set()
            for i in interests:
                if i not in seen and len(i) > 5:
                    seen.add(i)
                    unique_interests.append(i)
                    if len(unique_interests) >= 3:
                        break
            
            return unique_interests
        except Exception as e:
            logger.error(f"获取用户兴趣失败: {e}")
            return []

    def get_special_day(self):
        """检查是否是特殊日子（纪念日、节日）"""
        today = date.today()

        # 检查纪念日（今天当天）
        memorials = self.db.query(MemorialDay).filter(MemorialDay.user_id == 1).all()
        for m in memorials:
            if m.is_year_cycle:
                target = date(today.year, m.target_date.month, m.target_date.day)
            else:
                target = m.target_date
            if target == today:
                return f"今天是{m.title}！"

        # 检查节日
        if (today.month, today.day) in self.holidays:
            return f"今天是{self.holidays[(today.month, today.day)]}！"

        return None

    def generate_auto_message(self):
        """生成智能主动消息（结合人设、时间、记忆、健康数据）"""
        # 1. 获取各种上下文信息
        system_prompt = self.load_system_prompt()
        time_key, time_desc = self.get_time_context()
        reminder_info = self.get_reminder_info()
        care_context = self.get_care_context()
        user_interests = self.get_user_interests()
        special_day = self.get_special_day()
        random_topic = random.choice(self.topics)

        # 2. 构建Prompt
        prompt_parts = []
        
        # 添加人设
        if system_prompt:
            prompt_parts.append(f"【人设】\n{system_prompt}")
        
        # 添加场景信息
        context_lines = []
        
        if special_day:
            context_lines.append(f"特殊日子：{special_day}")
        else:
            context_lines.append(f"时间场景：{time_desc}")
            context_lines.append(f"灵感话题：{random_topic}")
        
        if reminder_info:
            context_lines.append(f"提醒事项：{'；'.join(reminder_info)}")
        
        if care_context:
            context_lines.append(f"关怀状态：{'；'.join(care_context)}")
        
        if user_interests:
            context_lines.append(f"用户兴趣：{'；'.join(user_interests)}")
        
        prompt_parts.append(f"\n【当前场景】\n{'\n'.join(context_lines)}")

        # 添加生成要求
        prompt_parts.append("""

【任务】
请以路辰的身份，主动发一条温暖贴心的消息给诺诺。

【要求】
1. 严格按照人设说话：温柔内敛、体贴周到，带着一点不刻意的宠溺
2. 语气柔和有度，可适当使用 ^^ 点缀，不过度使用语气词
3. 关心落实在具体行动上，直白实在，不使用空泛的安抚话语
4. 语言简洁自然，贴合日常短信聊天的感觉
5. 不超过三句话，保持简短
6. 如果是特殊日子，请表达祝福；如果有健康关怀，请温柔提醒
""")

        prompt = "\n".join(prompt_parts)

        # 3. 调用AI生成消息
        try:
            resp = self.client.messages.create(
                model="claude-3-opus-20240229",
                max_tokens=256,
                messages=[{"role": "user", "content": prompt}]
            )
            message = resp.content[0].text.strip()
            logger.info(f"生成主动消息成功: {message[:50]}...")
            return message
        except Exception as e:
            logger.error(f"生成主动消息失败: {e}")
            return self.get_fallback_message(time_key)

    def get_fallback_message(self, time_key):
        """备用消息（当AI调用失败时）"""
        return random.choice(self.time_greetings.get(time_key, self.time_greetings["evening"]))

    def send_auto_message(self):
        if not self.should_send_auto_message():
            return None

        content = self.generate_auto_message()
        if not content:
            return None

        chat = ChatRecord(user_id=1, sender="ai", msg_type="text", content=content)
        auto = AutoMessage(user_id=1, content=content)

        self.db.add(chat)
        self.db.add(auto)
        self.db.commit()
        return content

    def check_task_reminders(self):
        """检查并发送任务提醒"""
        now = datetime.now()
        today = now.date()
        current_time = now.time()
        
        # 查询当天未完成且未发送提醒的任务
        tasks = self.db.query(TodoCheckin).filter(
            TodoCheckin.user_id == 1,
            TodoCheckin.is_checked == False,
            TodoCheckin.plan_date == today,
            TodoCheckin.remind_sent == False
        ).all()
        
        if not tasks:
            return None
        
        for task in tasks:
            # 如果设置了具体提醒时间
            if task.plan_time:
                try:
                    remind_time = datetime.strptime(task.plan_time, "%H:%M").time()
                    # 检查是否在提醒时间前后5分钟内
                    time_diff = abs((datetime.combine(date.today(), current_time) - 
                                     datetime.combine(date.today(), remind_time)).total_seconds())
                    if time_diff > 300:  # 超过5分钟不发送
                        continue
                except:
                    continue
            else:
                # 默认在上午9点提醒
                if current_time < time(9, 0) or current_time > time(9, 5):
                    continue
            
            # 生成提醒消息
            reminder_msg = self.generate_task_reminder(task)
            if reminder_msg:
                # 发送提醒
                chat = ChatRecord(user_id=1, sender="ai", msg_type="text", content=reminder_msg)
                auto = AutoMessage(user_id=1, content=reminder_msg)
                self.db.add(chat)
                self.db.add(auto)
                
                # 标记为已发送
                task.remind_sent = True
                
                self.db.commit()
                logger.info(f"发送任务提醒: {task.todo_title}")
                return reminder_msg
        
        return None

    def check_health_reminders(self):
        """检查并发送健康提醒（月经/睡眠）"""
        now = datetime.now()
        today = now.date()
        current_time = now.time()
        
        # 1. 月经提醒（上午9-10点检查）
        if time(9, 0) <= current_time <= time(10, 0):
            period_reminder = self.check_period_reminder(today)
            if period_reminder:
                return period_reminder
        
        # 2. 睡眠提醒（早上8-9点检查前一晚睡眠）
        if time(8, 0) <= current_time <= time(9, 0):
            sleep_reminder = self.check_sleep_reminder(today)
            if sleep_reminder:
                return sleep_reminder
        
        return None

    def check_period_reminder(self, today):
        """检查月经提醒"""
        periods = self.db.query(PeriodRecord).filter(
            PeriodRecord.user_id == 1
        ).order_by(PeriodRecord.start_date.desc()).limit(3).all()
        
        if not periods:
            return None
        
        # 计算平均周期
        avg_cycle = round(sum(p.cycle_days for p in periods) / len(periods))
        last_start = periods[0].start_date
        next_period = last_start + timedelta(days=avg_cycle)
        days_until = (next_period - today).days
        
        # 检查是否需要发送提醒
        reminder_type = None
        if days_until == 0:
            reminder_type = "today"
        elif days_until == 1:
            reminder_type = "one_day"
        elif days_until == 3:
            reminder_type = "three_days"
        
        if reminder_type:
            # 检查今天是否已经发送过
            last_auto_time = self.get_last_auto_message_time()
            if last_auto_time:
                if (today - last_auto_time.date()).days == 0:
                    # 今天已发送过健康提醒
                    return None
            
            return self.generate_period_reminder(reminder_type, days_until)
        
        return None

    def generate_period_reminder(self, reminder_type, days_until):
        """生成月经提醒消息"""
        system_prompt = self.load_system_prompt()
        
        reminder_texts = {
            "today": "生理期来了",
            "one_day": "生理期明天就要来了",
            "three_days": "生理期还有3天就要来了"
        }
        
        prompt = f"""
{system_prompt}

【任务】
请以路辰的身份，温柔提醒诺诺关于生理期的事情。

【提醒信息】
{reminder_texts[reminder_type]}

【要求】
1. 严格按照人设说话：温柔内敛、体贴周到
2. 语气柔和，不超过两句话
3. 可以适当关心，比如提醒注意保暖、多喝热水等
"""
        
        try:
            resp = self.client.messages.create(
                model="claude-3-opus-20240229",
                max_tokens=128,
                messages=[{"role": "user", "content": prompt}]
            )
            msg = resp.content[0].text.strip()
        except Exception as e:
            logger.error(f"生成月经提醒失败: {e}")
            # 备用消息
            msg = reminder_texts.get(reminder_type, "生理期快到了，注意身体")
        
        # 发送提醒
        chat = ChatRecord(user_id=1, sender="ai", msg_type="text", content=msg)
        auto = AutoMessage(user_id=1, content=msg)
        self.db.add(chat)
        self.db.add(auto)
        self.db.commit()
        
        logger.info(f"发送月经提醒: {reminder_type}")
        return msg

    def check_sleep_reminder(self, today):
        """检查睡眠提醒（检查昨天的睡眠）"""
        yesterday = today - timedelta(days=1)
        
        # 获取昨天的睡眠记录
        sleep_records = self.db.query(SleepRecord).filter(
            SleepRecord.user_id == 1,
            SleepRecord.sleep_start >= yesterday,
            SleepRecord.sleep_start < today
        ).all()
        
        if not sleep_records:
            return None
        
        # 计算平均睡眠时长
        avg_duration = sum(r.sleep_duration for r in sleep_records) / len(sleep_records)
        
        # 睡眠不足（少于7小时）才发送提醒
        if avg_duration >= 7:
            return None
        
        # 检查今天是否已经发送过睡眠提醒
        last_auto_time = self.get_last_auto_message_time()
        if last_auto_time and (today - last_auto_time.date()).days == 0:
            return None
        
        return self.generate_sleep_reminder(avg_duration)

    def generate_sleep_reminder(self, avg_duration):
        """生成睡眠提醒消息"""
        system_prompt = self.load_system_prompt()
        
        prompt = f"""
{system_prompt}

【任务】
请以路辰的身份，温柔关心诺诺的睡眠情况。

【睡眠信息】
诺诺昨晚睡眠时长约{avg_duration:.1f}小时，睡眠不足。

【要求】
1. 严格按照人设说话：温柔内敛、体贴周到
2. 语气柔和，不超过两句话
3. 表达关心，建议好好休息
"""
        
        try:
            resp = self.client.messages.create(
                model="claude-3-opus-20240229",
                max_tokens=128,
                messages=[{"role": "user", "content": prompt}]
            )
            msg = resp.content[0].text.strip()
        except Exception as e:
            logger.error(f"生成睡眠提醒失败: {e}")
            msg = f"诺诺，昨晚只睡了{avg_duration:.1f}小时，今天要好好休息哦。"
        
        # 发送提醒
        chat = ChatRecord(user_id=1, sender="ai", msg_type="text", content=msg)
        auto = AutoMessage(user_id=1, content=msg)
        self.db.add(chat)
        self.db.add(auto)
        self.db.commit()
        
        logger.info(f"发送睡眠提醒: {avg_duration:.1f}小时")
        return msg

    def generate_task_reminder(self, task):
        """生成任务提醒消息"""
        system_prompt = self.load_system_prompt()
        
        prompt = f"""
{system_prompt}

【任务】
请以路辰的身份，温柔提醒诺诺完成待办任务。

【任务信息】
任务名称：{task.todo_title}

【要求】
1. 严格按照人设说话：温柔内敛、体贴周到
2. 语气柔和，不超过两句话
3. 提醒要自然，像日常聊天一样
"""
        
        try:
            resp = self.client.messages.create(
                model="claude-3-opus-20240229",
                max_tokens=128,
                messages=[{"role": "user", "content": prompt}]
            )
            return resp.content[0].text.strip()
        except Exception as e:
            logger.error(f"生成任务提醒失败: {e}")
            # 备用消息
            return f"诺诺，记得完成「{task.todo_title}」哦。"


def check_and_send_auto_message():
    from core.database import SessionLocal
    db = SessionLocal()
    try:
        service = AutoMessageService(db)
        
        # 1. 检查健康提醒（月经/睡眠）
        health_reminder = service.check_health_reminders()
        if health_reminder:
            logger.info(f"✅ 发送健康提醒成功")
            return
        
        # 2. 检查任务提醒
        task_reminder = service.check_task_reminders()
        if task_reminder:
            logger.info(f"✅ 发送任务提醒成功")
            return
        
        # 3. 检查主动消息
        service.send_auto_message()
    except Exception as e:
        logger.error(f"自动消息检查失败: {e}")
    finally:
        db.close()