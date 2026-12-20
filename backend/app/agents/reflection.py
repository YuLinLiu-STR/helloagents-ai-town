"""反思与日记：基于真实世界事件与记忆生成 NPC 日记 / 日报文本。"""
from __future__ import annotations

from app.simulation.time_system import action_label, weather_label

DIARY_STYLES = {
    "zero": ("第{day}天，{weather}。", "今天{summary}。\n\n模型还是没跑完，不过至少比昨天近了一点。\n\n{extra}"),
    "rain": ("第{day}天，{weather}。", "今天{summary}。\n\n街角的灯亮起来的时候，我突然觉得一切都会好起来。\n\n{extra}"),
    "chen": ("第{day}天，{weather}。", "今天{summary}。\n\n进度在掌控之中，明天继续推进。\n\n{extra}"),
    "summer": ("第{day}天，{weather}。", "今天{summary}。\n\n店里来了不少客人，杯子洗了一摞又一摞，心里却是满的。\n\n{extra}"),
    "m07": ("第{day}天，{weather}。", "今日总结：{summary}。\n\n系统运行稳定。我记录了 {count} 条新记忆，其中有一条我还不太理解，但已妥善保存。\n\n{extra}"),
    "echo": ("第{day}天，{weather}。", "今天{summary}。\n\n白天没什么意思，晚上才是我的时间。\n\n{extra}"),
    "pixel": ("第{day}天，{weather}。", "今天{summary}。\n\n喵。\n\n{extra}"),
}


def build_diary(character: dict, world, memories: list, actions: list) -> str:
    cid = character.get("id", "")
    head_tpl, body_tpl = DIARY_STYLES.get(cid, ("第{day}天，{weather}。", "今天{summary}。\n\n{extra}"))
    head = head_tpl.format(day=world.day, weather=weather_label(world.weather))
    if actions:
        uniq = []
        for a in actions:
            label = action_label(a.action)
            if label not in uniq:
                uniq.append(label)
        summary = "、".join(uniq[:3]) + "，日子过得很快"
    else:
        summary = "平静地度过了一天"
    extra = ""
    if memories:
        extra = "记得的事：" + memories[0].content
    body = body_tpl.format(day=world.day, weather=weather_label(world.weather), summary=summary,
                           count=len(memories), extra=extra).strip()
    return head + "\n\n" + body


def build_daily_news(world, today_events: list, news_items: list) -> dict:
    """根据真实事件记录拼装小镇日报摘要。"""
    sections = []
    for ev in today_events:
        news = ev.get("news") or {}
        if news:
            sections.append(f"【{news.get('category', '城市')}】{news.get('title', ev['name'])}")
    for n in news_items[:4]:
        line = f"【{n.category}】{n.title}"
        if line not in sections:
            sections.append(line)
    if not sections:
        sections.append("【城市】小镇今日风平浪静，居民们按部就班地生活着")
    body = "\n".join(sections)
    return {
        "category": "日报",
        "title": f"霓虹小镇日报 · 第{world.day}天",
        "summary": f"今日天气：{weather_label(world.weather)}。{sections[0]}",
        "content": f"NEON DAILY · 霓虹小镇日报\n第{world.day}天 · {weather_label(world.weather)}\n\n{body}\n\n今日天气：{weather_label(world.weather)}",
    }
