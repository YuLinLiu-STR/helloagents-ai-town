"""游戏时间工具。"""
from __future__ import annotations

WEATHER_LABELS = {
    "clear": "晴",
    "cloudy": "多云",
    "light_rain": "小雨",
    "heavy_rain": "大雨",
}

PERIOD_LABELS = {
    "dawn": "清晨",
    "morning": "上午",
    "afternoon": "午后",
    "sunset": "黄昏",
    "evening": "傍晚",
    "night": "夜晚",
}

ACTION_LABELS = {
    "idle": "发呆",
    "walk": "散步",
    "move_to": "移动中",
    "work": "工作",
    "sit": "坐着",
    "eat": "用餐",
    "drink_coffee": "喝咖啡",
    "rest": "休息",
    "talk": "交谈",
    "read": "阅读",
    "use_computer": "使用电脑",
    "play_music": "演奏音乐",
    "observe": "观察",
    "sleep": "睡觉",
    "wake_up": "起床",
    "free_time": "自由活动",
    "charge": "充电",
    "meeting": "开会",
    "attend_meeting": "参加会议",
    "repair_coffee": "修理咖啡机",
    "repair_coffee_machine": "修理咖啡机",
    "inspect_server": "检查服务器",
    "inspect_robot": "检查机器人",
    "turn_on_emergency_light": "打开应急灯",
    "find_charging_station": "寻找充电站",
    "find_shelter": "寻找避雨处",
    "observe_rain": "看雨",
    "watch_show": "看演出",
    "search_cat": "寻找 Pixel",
    "hide": "躲起来",
    "promote_coffee": "推荐新品",
    "patrol": "巡逻",
    "drink": "喝水",
    "discuss": "讨论",
    "inspect": "查看",
    "barista": "制作咖啡",
    "social": "社交",
}


def period_of(hour: int) -> str:
    if 5 <= hour < 7:
        return "dawn"
    if 7 <= hour < 12:
        return "morning"
    if 12 <= hour < 16:
        return "afternoon"
    if 16 <= hour < 18:
        return "sunset"
    if 18 <= hour < 20:
        return "evening"
    return "night"


def abs_minute(day: int, minute: int) -> int:
    return day * 1440 + minute


def split_abs(abs_min: int) -> tuple[int, int]:
    return abs_min // 1440, abs_min % 1440


def fmt_hm(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def parse_hm(text: str) -> int:
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def weekday_name(day: int) -> str:
    # 第 1 天设定为星期一
    names = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    return names[(day - 1) % 7]


def period_label(period: str) -> str:
    return PERIOD_LABELS.get(period, period)


def weather_label(weather: str) -> str:
    return WEATHER_LABELS.get(weather, weather)


def action_label(action: str) -> str:
    return ACTION_LABELS.get(action, action)
