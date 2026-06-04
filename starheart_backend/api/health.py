from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from core.database import get_db
from models.chat import SleepRecord, PeriodRecord
from datetime import datetime, date, timedelta
import logging
import io
import base64
import requests
import os
from dotenv import load_dotenv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# 确保加载正确的 .env 文件
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))
router = APIRouter(tags=["健康记录"])

logger = logging.getLogger(__name__)

# ==============================
# 睡眠记录接口
# ==============================

class SleepRecordCreate(BaseModel):
    date: str         # "YYYY-MM-DD"
    start_time: str   # "HH:MM"
    end_time: str     # "HH:MM"
    quality: int = 3  # 1-5
    note: str = ""


@router.post("/sleep")
def add_sleep_record(
    data: SleepRecordCreate,
    db: Session = Depends(get_db)
):
    """新增睡眠记录"""
    try:
        # 调试日志：打印收到的数据
        logger.info(f"收到睡眠记录请求: {data.dict()}")
        
        # 组合日期和时间
        sleep_start_str = f"{data.date} {data.start_time}:00"
        sleep_end_str = f"{data.date} {data.end_time}:00"
        
        start_dt = datetime.strptime(sleep_start_str, "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.strptime(sleep_end_str, "%Y-%m-%d %H:%M:%S")
        
        # 如果结束时间早于开始时间，说明是跨天的（比如 23:00 - 07:00）
        if end_dt <= start_dt:
            end_dt = end_dt + timedelta(days=1)
        
        if data.quality < 1 or data.quality > 5:
            raise HTTPException(status_code=400, detail="睡眠质量必须在1-5之间")
        
        duration = (end_dt - start_dt).total_seconds() / 3600  # 转换为小时
        
        record = SleepRecord(
            user_id=1,
            sleep_start=start_dt,
            sleep_end=end_dt,
            sleep_duration=round(duration, 2),
            quality=data.quality,
            note=data.note
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        
        logger.info(f"睡眠记录已添加，时长: {duration:.2f}小时，质量: {data.quality}")
        return {
            "id": record.id,
            "sleep_start": sleep_start_str,
            "sleep_end": sleep_end_str,
            "sleep_duration": round(duration, 2),
            "quality": data.quality,
            "note": data.note
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用YYYY-MM-DD HH:MM")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加睡眠记录失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")


@router.get("/sleep")
def get_sleep_records(
    start_date: str = None,
    end_date: str = None,
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """查询睡眠记录列表"""
    try:
        query = db.query(SleepRecord).filter(SleepRecord.user_id == 1)
        
        if start_date:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            query = query.filter(SleepRecord.sleep_start >= start_dt)
        
        if end_date:
            end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(SleepRecord.sleep_start < end_dt)
        
        total = query.count()
        records = query.order_by(SleepRecord.sleep_start.desc()).offset(
            (page - 1) * limit
        ).limit(limit).all()
        
        result = [{
            "id": r.id,
            "sleep_start": r.sleep_start.strftime("%Y-%m-%d %H:%M:%S"),
            "sleep_end": r.sleep_end.strftime("%Y-%m-%d %H:%M:%S"),
            "sleep_duration": r.sleep_duration,
            "quality": r.quality,
            "note": r.note,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for r in records]
        
        return {
            "data": result,
            "total": total,
            "page": page,
            "limit": limit
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用YYYY-MM-DD")
    except Exception as e:
        logger.error(f"查询睡眠记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.get("/sleep/weekly-chart")
def get_weekly_sleep_chart(
    db: Session = Depends(get_db)
):
    """获取每周睡眠图表数据"""
    try:
        # 获取最近7天的睡眠记录
        seven_days_ago = datetime.now() - timedelta(days=7)
        
        # 先查询所有记录（调试用）
        all_records = db.query(SleepRecord).filter(
            SleepRecord.user_id == 1
        ).all()
        logger.info(f"数据库中共有 {len(all_records)} 条睡眠记录")
        
        # 再查询最近7天的，按创建时间排序（确保最新的记录在后，用于覆盖）
        records = db.query(SleepRecord).filter(
            SleepRecord.user_id == 1,
            SleepRecord.sleep_start >= seven_days_ago
        ).order_by(SleepRecord.created_at).all()
        
        logger.info(f"最近7天有 {len(records)} 条记录")
        
        if not records:
            return {
                "chart_base64": "",
                "data": [],
                "daily": [],
                "late_days": 0
            }
        
        # 按日期分组，同一天只保留最新的一条记录（覆盖模式）
        daily_data = {}
        daily_times = {}
        for record in records:
            date_key = record.sleep_start.date()
            # 如果该日期已有记录，覆盖掉（保留最新的）
            daily_data[date_key] = [record.sleep_duration]
            daily_times[date_key] = {
                'sleep_start': record.sleep_start.strftime('%H:%M'),
                'sleep_end': record.sleep_end.strftime('%H:%M')
            }
        
        logger.info(f"处理了 {len(daily_data)} 天的数据: {[d.strftime('%Y-%m-%d') for d in sorted(daily_data.keys())]}")
        
        # 计算每日时长（现在已经是一条记录了）
        dates = sorted(daily_data.keys())
        avg_durations = [daily_data[d][0] for d in dates]
        
        # 生成图表
        plt.figure(figsize=(8, 4))
        plt.plot(dates, avg_durations, marker='o', linestyle='-', color='#6366f1', linewidth=2)
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        plt.gcf().autofmt_xdate()
        plt.title('近7天睡眠时长', fontsize=14)
        plt.xlabel('日期', fontsize=12)
        plt.ylabel('睡眠时长(小时)', fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.ylim(bottom=0)
        
        # 保存为base64
        buf = io.BytesIO()
        plt.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        img_base64 = base64.b64encode(buf.read()).decode('utf-8')
        plt.close()
        
        # 计算熬夜天数（1:00之后入睡算熬夜）- 只统计唯一日期
        late_dates = set()
        for record in records:
            if record.sleep_start.hour >= 1:
                late_dates.add(record.sleep_start.date())
        late_days = len(late_dates)
        
        # 构建每日数据（包含时间）
        daily_list = []
        for i, d in enumerate(dates):
            daily_list.append({
                "date": d.strftime("%Y-%m-%d"),
                "avg_duration": round(avg_durations[i], 2),
                "sleep_start": daily_times[d]['sleep_start'],
                "sleep_end": daily_times[d]['sleep_end']
            })
        
        logger.info(f"返回的 daily 数组: {daily_list}")
        
        return {
            "chart_base64": img_base64,
            "data": [
                {"date": d.strftime("%Y-%m-%d"), "avg_duration": round(avg_durations[i], 2)}
                for i, d in enumerate(dates)
            ],
            "daily": daily_list,
            "late_days": late_days
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成睡眠图表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


# ==============================
# 生理周期记录接口
# ==============================

class PeriodRecordCreate(BaseModel):
    start_date: str  # "YYYY-MM-DD"
    end_date: str = None
    cycle_days: int = 28
    note: str = ""


@router.post("/period")
def add_period_record(
    data: PeriodRecordCreate,
    db: Session = Depends(get_db)
):
    try:
        start_dt = datetime.strptime(data.start_date, "%Y-%m-%d").date()
        end_dt = datetime.strptime(data.end_date, "%Y-%m-%d").date() if data.end_date else None
        
        if end_dt and end_dt < start_dt:
            raise HTTPException(status_code=400, detail="结束日期必须晚于开始日期")
        
        if data.cycle_days < 20 or data.cycle_days > 45:
            raise HTTPException(status_code=400, detail="周期天数应在20-45天之间")
        
        record = PeriodRecord(
            user_id=1,
            start_date=start_dt,
            end_date=end_dt,
            cycle_days=data.cycle_days,
            note=data.note
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        
        logger.info(f"生理周期记录已添加，开始日期: {data.start_date}")
        return {
            "id": record.id,
            "start_date": data.start_date,
            "end_date": data.end_date,
            "cycle_days": data.cycle_days,
            "note": data.note
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="日期格式错误，请使用YYYY-MM-DD")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加生理周期记录失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")


@router.get("/period")
def get_period_records(
    page: int = 1,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """查询生理周期记录列表"""
    try:
        query = db.query(PeriodRecord).filter(PeriodRecord.user_id == 1)
        total = query.count()
        records = query.order_by(PeriodRecord.start_date.desc()).offset(
            (page - 1) * limit
        ).limit(limit).all()
        
        result = [{
            "id": r.id,
            "start_date": r.start_date.strftime("%Y-%m-%d"),
            "end_date": r.end_date.strftime("%Y-%m-%d") if r.end_date else None,
            "cycle_days": r.cycle_days,
            "note": r.note,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
        } for r in records]
        
        return {
            "data": result,
            "total": total,
            "page": page,
            "limit": limit
        }
    except Exception as e:
        logger.error(f"查询生理周期记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


@router.get("/period/predict")
def predict_next_period(
    db: Session = Depends(get_db)
):
    """预测下次生理期日期"""
    try:
        # 获取最近几条记录计算平均周期
        recent_records = db.query(PeriodRecord).filter(
            PeriodRecord.user_id == 1
        ).order_by(PeriodRecord.start_date.desc()).limit(3).all()
        
        if not recent_records:
            return {"message": "暂无足够数据进行预测", "next_period_date": None}
        
        # 计算平均周期
        avg_cycle = round(sum(r.cycle_days for r in recent_records) / len(recent_records))
        
        # 获取最近一次开始日期
        last_start = recent_records[0].start_date
        
        # 预测下次日期
        next_period = last_start + timedelta(days=avg_cycle)
        today = date.today()
        days_until = (next_period - today).days
        
        return {
            "average_cycle_days": avg_cycle,
            "last_period_start": last_start.strftime("%Y-%m-%d"),
            "next_period_date": next_period.strftime("%Y-%m-%d"),
            "days_until_next": days_until,
            "status": "即将到来" if days_until >= 0 else "已过"
        }
    except Exception as e:
        logger.error(f"预测生理期失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@router.delete("/period/{record_id}")
def delete_period_record(
    record_id: int,
    db: Session = Depends(get_db)
):
    """删除生理周期记录"""
    try:
        record = db.query(PeriodRecord).filter(
            PeriodRecord.id == record_id,
            PeriodRecord.user_id == 1
        ).first()
        
        if not record:
            raise HTTPException(status_code=404, detail="记录不存在")
        
        db.delete(record)
        db.commit()
        
        logger.info(f"生理周期记录已删除，ID: {record_id}")
        return {"message": "删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除生理周期记录失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.delete("/period/{record_id}")
def delete_period_record(
    record_id: int,
    db: Session = Depends(get_db)
):
    """删除生理周期记录"""
    try:
        record = db.query(PeriodRecord).filter(
            PeriodRecord.id == record_id,
            PeriodRecord.user_id == 1
        ).first()

        if not record:
            raise HTTPException(status_code=404, detail="记录不存在")

        db.delete(record)
        db.commit()

        logger.info(f"生理周期记录已删除，ID: {record_id}")
        return {"message": "删除成功"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除生理周期记录失败: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


# ==============================
# 天气模块接口
# ==============================

@router.get("/weather")
def get_weather(
    city: str = "北京",
    lat: float = None,
    lon: float = None
):
    """获取天气信息（支持城市名或经纬度查询）"""
    try:
        # 使用心知天气API（使用私钥）
        weather_api_key = os.getenv("WEATHER_API_SECRET")
        weather_base_url = os.getenv("WEATHER_BASE_URL", "https://api.seniverse.com/v3/weather/now.json")
        
        # 调试日志
        logger.info(f"天气API私钥配置: {weather_api_key[:10]}..." if weather_api_key else "未配置")
        logger.info(f"查询城市: {city}")
        
        if not weather_api_key:
            # 模拟天气数据（用于开发测试）
            logger.warning("未配置WEATHER_API_SECRET，返回模拟数据")
            return get_mock_weather(city)
        
        # 构建请求参数
        params = {
            "key": weather_api_key,
            "language": "zh-Hans",
            "unit": "c"
        }
        
        if lat and lon:
            params["location"] = f"{lat}:{lon}"
        else:
            params["location"] = city
        
        # 调用天气API
        response = requests.get(weather_base_url, params=params, timeout=10)
        data = response.json()
        
        # ✅ 正确判断：只要有 results 就是成功
        if "results" not in data or len(data["results"]) == 0:
            logger.error(f"天气API调用失败: {data}")
            return get_mock_weather(city)
        
        # 日志打印成功信息
        weather_text = data["results"][0]["now"]["text"]
        temperature = data["results"][0]["now"]["temperature"]
        logger.info(f"{city}当前天气：{weather_text}，{temperature}℃")
        
        # 解析天气数据
        weather_data = data["results"][0]
        now = weather_data["now"]
        location = weather_data["location"]
        
        # 只使用API返回的字段，避免访问不存在的字段
        result = {
            "city": location["name"],
            "temperature": now["temperature"],
            "weather": now["text"],
            "wind_direction": now.get("wind_direction", ""),
            "wind_speed": now.get("wind_speed", ""),
            "humidity": now.get("humidity", ""),
            "visibility": now.get("visibility", ""),
            "pressure": now.get("pressure", ""),
            "update_time": weather_data.get("last_update", "")
        }
        # 添加出行建议
        tips = generate_travel_tips(now["text"], int(now["temperature"]))
        if tips:
            result["travel_tips"] = tips
        
        logger.info(f"成功获取真实天气数据: {location['name']}, {now['text']}, {now['temperature']}°C")
        return result
        
    except Exception as e:
        logger.error(f"获取天气失败: {str(e)}")
        # 返回模拟数据
        return get_mock_weather(city)


def get_mock_weather(city: str):
    """获取模拟天气数据（开发测试用）"""
    mock_data = {
        "北京": {
            "temperature": "26",
            "weather": "晴",
            "wind_direction": "南风",
            "wind_speed": "3",
            "humidity": "45",
            "visibility": "10",
            "pressure": "1015"
        },
        "上海": {
            "temperature": "28",
            "weather": "多云",
            "wind_direction": "东风",
            "wind_speed": "4",
            "humidity": "65",
            "visibility": "8",
            "pressure": "1012"
        },
        "广州": {
            "temperature": "32",
            "weather": "雷阵雨",
            "wind_direction": "东南风",
            "wind_speed": "5",
            "humidity": "85",
            "visibility": "5",
            "pressure": "1008"
        },
        "深圳": {
            "temperature": "30",
            "weather": "多云",
            "wind_direction": "西南风",
            "wind_speed": "4",
            "humidity": "75",
            "visibility": "7",
            "pressure": "1010"
        }
    }
    
    data = mock_data.get(city, mock_data["北京"])
    
    return {
        "city": city,
        "temperature": data["temperature"],
        "weather": data["weather"],
        "wind_direction": data["wind_direction"],
        "wind_speed": data["wind_speed"],
        "humidity": data["humidity"],
        "visibility": data["visibility"],
        "pressure": data["pressure"],
        "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "travel_tips": generate_travel_tips(data["weather"], int(data["temperature"]))
    }


def generate_travel_tips(weather: str, temperature: int):
    """根据天气生成出行建议"""
    tips = []
    
    # 天气状况建议
    if "雨" in weather:
        tips.append("记得带伞")
        tips.append("路面湿滑，注意安全")
    elif "雪" in weather:
        tips.append("注意保暖")
        tips.append("路面结冰，小心慢行")
    elif "晴" in weather:
        tips.append("天气晴朗，适合出行")
    elif "阴" in weather or "多云" in weather:
        tips.append("天气舒适")
    
    # 温度建议
    if temperature < 10:
        tips.append("天气寒冷，注意保暖")
    elif temperature >= 10 and temperature < 20:
        tips.append("天气微凉，建议穿薄外套")
    elif temperature >= 20 and temperature < 30:
        tips.append("天气舒适")
    elif temperature >= 30:
        tips.append("天气炎热，注意防暑")
        tips.append("记得补充水分")
    
    return tips if tips else ["天气适宜，适合出行"]