"""世界引擎：推进时间、天气、事件、NPC、社交，并持久化与广播。"""
from __future__ import annotations

import asyncio
import json
import logging
import math
import random
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import yaml
from sqlalchemy import delete, select, update

from app.agents import reflection
from app.config import Settings, get_settings
from app.database import repositories as repo
from app.database.connection import get_session_factory
from app.database.models import (
    NpcState,
    Relationship,
    WorldEvent,
    WorldState,
    utcnow,
)
from app.memory.memory_manager import memory_manager
from app.services.broadcast_service import broadcast_service
from app.simulation.event_system import EventSystem
from app.simulation.location_graph import get_location_graph
from app.simulation.npc_system import (
    NPCSystem,
    NpcRuntime,
    minutes_until_next,
    schedule_at,
)
from app.simulation.relationship_system import apply_signal, level_of
from app.simulation.time_system import (
    abs_minute,
    action_label,
    fmt_hm,
    period_of,
    split_abs,
    weather_label,
)
from app.simulation.weather_system import WeatherSystem

logger = logging.getLogger(__name__)

SOCIAL_OK_ACTIONS = {"free_time", "eat", "drink_coffee", "read", "work", "rest", "sit", "idle", "use_computer"}
INITIAL_NEWS = [
    ("科技", "NEON TECH 启动新一代情感模型测试", "林零主导的长期记忆项目进入联调阶段。", "NEON TECH 的实验室今晚依然亮着灯。"),
    ("生活", "猫咪咖啡厅推出限定试饮", "夏葵正在调试一款带橙皮香气的新品。", "猫咪咖啡厅的吧台后，夏葵正在试一款新的豆子。"),
    ("城市", "霓虹主干道完成照明升级", "今晚的旧城区将比往常更亮一些。", "市政机器人完成了主干道霓虹灯管的更换。"),
    ("活动", "Echo 本周将在 MOON 酒吧驻场", "地下音乐人 Echo 准备了一场全新的合成器现场。", "MOON 酒吧的舞台上，Echo 正在调音。"),
]
INITIAL_PUBLIC_MEMORIES = {
    "zero": [("我正在调试新一代情感模型，进展比预期慢。", 6, "focused", ["work", "model"]),
             ("小雨约我晚上去咖啡馆，我大概又会加班。", 5, "calm", ["rain", "appointment"])],
    "rain": [("今天傍晚的云是橘子汽水色的，我把它画进了设计稿。", 5, "happy", ["design", "sunset"]),
             ("我送过 Pixel 一颗玻璃弹珠。", 4, "happy", ["pixel", "gift"])],
    "chen": [("下周是产品发布节点，我需要盯紧进度。", 6, "confident", ["work", "release"])],
    "summer": [("店里新到了一批橙香咖啡豆。", 5, "happy", ["coffee", "cafe"]),
               ("Pixel 今天又在窗边睡了一下午。", 4, "happy", ["pixel", "cafe"])],
    "m07": [("我正在学习分辨人类的“累了”和“烦了”。", 5, "curious", ["emotion", "learning"]),
            ("夏葵店长教过我拉花，成功率 83%。", 4, "curious", ["coffee", "skill"])],
    "echo": [("我准备在 MOON 酒吧办一场全城都能听见的演出。", 7, "excited", ["music", "show"])],
    "pixel": [("旧城区广场有一颗很亮的玻璃珠。", 4, "curious", ["oldtown", "shiny"])],
}


@dataclass
class WorldRuntime:
    revision: int = 1
    day: int = 1
    minute: int = 1110
    weather: str = "clear"
    next_weather: str = "light_rain"
    weather_until_minute: int = 0
    paused: bool = False
    active_event_id: str | None = None
    stats_day: int = 1
    actions_today: int = 0
    social_today: int = 0
    dialogues_today: int = 0
    last_social_at: datetime | None = None
    last_event_check_minute: int = 0
    last_weather_check_minute: int = 0
    started_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def abs_minute(self) -> int:
        return self.day * 1440 + self.minute

    def to_row_dict(self) -> dict:
        return {
            "revision": self.revision, "day": self.day, "minute": self.minute, "weather": self.weather,
            "next_weather": self.next_weather, "weather_until_minute": self.weather_until_minute,
            "paused": self.paused, "active_event_id": self.active_event_id, "stats_day": self.stats_day,
            "actions_today": self.actions_today, "social_today": self.social_today,
            "dialogues_today": self.dialogues_today, "last_social_at": self.last_social_at,
            "last_event_check_minute": self.last_event_check_minute,
            "last_weather_check_minute": self.last_weather_check_minute,
            "started_at": self.started_at or utcnow(), "updated_at": utcnow(),
        }

    @classmethod
    def from_row(cls, row: WorldState) -> "WorldRuntime":
        return cls(
            revision=row.revision, day=row.day, minute=row.minute, weather=row.weather,
            next_weather=row.next_weather, weather_until_minute=row.weather_until_minute,
            paused=row.paused, active_event_id=row.active_event_id, stats_day=row.stats_day,
            actions_today=row.actions_today, social_today=row.social_today,
            dialogues_today=row.dialogues_today, last_social_at=row.last_social_at,
            last_event_check_minute=row.last_event_check_minute,
            last_weather_check_minute=row.last_weather_check_minute,
            started_at=row.started_at, updated_at=row.updated_at,
        )


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


class WorldEngine:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.graph = get_location_graph()
        self.characters = self._load_characters()
        self.rng = random.Random()
        self.npc_system = NPCSystem(self.graph, self.characters, rng=random.Random(20260101))
        self.event_system = EventSystem()
        self.weather_system = WeatherSystem()
        self.world: WorldRuntime = WorldRuntime()
        self.npcs: dict[str, NpcRuntime] = {}
        self.initialized = False
        self.last_activity: float = time.monotonic()
        self._task: asyncio.Task | None = None
        self._bg_task: asyncio.Task | None = None
        self._stop = asyncio.Event()
        self._minute_accumulator = 0.0
        self._last_save_real = 0.0
        self._last_social_check = 0.0
        self._last_event_check = 0.0
        self._last_weather_check = 0.0
        self._last_heartbeat = 0.0
        self._last_persist_revision = -1
        self._outbox: list[dict] = []
        self._pending_logs: list[dict] = []
        self._pending_speech: list[tuple[float, str, str, str]] = []
        self._pending_news: list[dict] = []
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # 加载
    # ------------------------------------------------------------------
    def _load_characters(self) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for path in sorted(self.settings.characters_dir.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if data and data.get("id"):
                out[data["id"]] = data
        return out

    async def initialize(self) -> None:
        """加载存档或创建初始世界（幂等，服务器重启后恢复最近存档）。"""
        if self.initialized:
            return
        async with self._lock:
            if self.initialized:
                return
            factory = get_session_factory()
            async with factory() as db:
                row = await repo.get_world(db)
                if row is None:
                    await self._create_initial_world(db)
                else:
                    self.world = WorldRuntime.from_row(row)
                    npc_rows = await repo.get_npc_states(db)
                    self.npcs = {r.npc_id: NpcRuntime.from_row(r) for r in npc_rows}
                    # 补齐缺失的 NPC
                    for cid in self.characters:
                        if cid not in self.npcs:
                            init = self.npc_system.create_initial_runtime(self.world.day, self.world.minute)
                            self.npcs[cid] = init[cid]
                    await self._restore_events(db)
                await db.commit()
            self.initialized = True
            self._last_save_real = time.monotonic()
            self._last_social_check = time.monotonic()
            self._last_event_check = time.monotonic()
            self._last_weather_check = time.monotonic()
            self._last_heartbeat = time.monotonic()
            logger.info("world initialized: day=%d %s weather=%s npcs=%d revision=%d",
                        self.world.day, fmt_hm(self.world.minute), self.world.weather, len(self.npcs), self.world.revision)

    async def _create_initial_world(self, db) -> None:
        s = self.settings
        day, minute = s.world_initial_day, s.world_initial_hour * 60 + s.world_initial_minute
        start_abs = abs_minute(day, minute)
        world_row = await repo.create_world(db, day, minute, s.world_initial_weather, "light_rain")
        world_row.weather_until_minute = start_abs + 25  # 初始：晴转小雨
        world_row.last_weather_check_minute = start_abs
        await db.flush()
        self.world = WorldRuntime.from_row(world_row)
        self.npcs = self.npc_system.create_initial_runtime(day, minute)
        for cid, rt in self.npcs.items():
            d = rt.to_row_dict()
            db.add(NpcState(**d))
        await db.flush()
        # 初始新闻
        for cat, title, summary, content in INITIAL_NEWS:
            await repo.add_news(db, cat, title, summary, content, None, day)
        # 初始公共关系
        await self._seed_public_relations(db)
        # 初始公共记忆
        for cid, mems in INITIAL_PUBLIC_MEMORIES.items():
            for content, importance, emotion, tags in mems:
                await memory_manager.add_public(db, npc_id=cid, content=content, importance=importance,
                                                emotion=emotion, tags=tags, game_day=day)
        # 启动消息：为已有会话发送欢迎消息（新会话在创建时单独发送）
        await db.flush()

    async def _seed_public_relations(self, db) -> None:
        path = self.settings.data_dir / "npc_relations.yaml"
        if not path.exists():
            return
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        existing = await repo.list_relationships(db, "public")
        if existing:
            return
        for r in data.get("relations", []):
            db.add(Relationship(session_id="public", source_id=r["source"], target_id=r["target"],
                                affection=r["affection"], trust=r["trust"], respect=r["respect"],
                                familiarity=r["familiarity"], conflict=r["conflict"]))
        await db.flush()

    async def _restore_events(self, db) -> None:
        res = await db.execute(select(WorldEvent).order_by(WorldEvent.id.desc()))
        rows = list(res.scalars().all())
        last_ended: dict[str, int] = {}
        active_row = None
        for r in rows:
            if r.status == "ended":
                last_ended[r.event_id] = max(last_ended.get(r.event_id, 0), r.end_minute)
            elif r.status == "active" and active_row is None:
                active_row = r
        active_runtime = None
        if active_row is not None:
            cfg = self.event_system.events.get(active_row.event_id, {})
            active_runtime = {
                "event_id": active_row.event_id, "name": active_row.name,
                "icon": cfg.get("icon", "spark"), "announcement": active_row.announcement,
                "effects": json.loads(active_row.effects or "{}"),
                "reactions": json.loads(active_row.reactions or "{}"),
                "start_abs": active_row.start_minute, "end_abs": active_row.end_minute,
                "duration_minutes": active_row.end_minute - active_row.start_minute,
                "db_id": active_row.id, "news": cfg.get("news"), "task": cfg.get("task"),
            }
            if self.world.abs_minute >= active_row.end_minute:
                # 离线期间事件已结束：直接恢复状态
                active_row.status = "ended"
                active_row.ended_at = utcnow()
                last_ended[active_row.event_id] = active_row.end_minute
                self.world.active_event_id = None
                active_runtime = None
            else:
                self.world.active_event_id = active_row.event_id
        self.event_system.restore(active_runtime, last_ended)

    # ------------------------------------------------------------------
    # 生命周期
    # ------------------------------------------------------------------
    async def start(self) -> None:
        await self.initialize()
        self._stop.clear()
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._tick_loop(), name="world-tick")
        if self._bg_task is None or self._bg_task.done():
            self._bg_task = asyncio.create_task(self._maintenance_loop(), name="world-maintenance")

    async def stop(self) -> None:
        self._stop.set()
        for task in (self._task, self._bg_task):
            if task is not None:
                task.cancel()
        for task in (self._task, self._bg_task):
            if task is not None:
                try:
                    await task
                except (asyncio.CancelledError, Exception):
                    pass
        self._task = None
        self._bg_task = None
        try:
            await self.save()
        except Exception as exc:
            logger.warning("shutdown save failed: %s", type(exc).__name__)

    def touch_activity(self) -> None:
        self.last_activity = time.monotonic()
        if self.world.paused:
            self.world.paused = False
            self.world.updated_at = utcnow()
            logger.info("world resumed by visitor activity")
            asyncio.create_task(self._broadcast_status())

    async def _tick_loop(self) -> None:
        interval = max(0.05, float(self.settings.world_tick_interval_seconds))
        last = time.monotonic()
        while not self._stop.is_set():
            try:
                await asyncio.sleep(interval)
                now = time.monotonic()
                dt = now - last
                last = now
                await self.tick(dt)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.exception("world tick error: %s", exc)
                await asyncio.sleep(0.5)

    async def _maintenance_loop(self) -> None:
        while not self._stop.is_set():
            try:
                await asyncio.sleep(300)
                factory = get_session_factory()
                async with factory() as db:
                    n = await repo.cleanup_expired_sessions(db)
                    m = await repo.cleanup_old_actions(db, self.settings.world_action_retention_days)
                    await db.commit()
                if n or m:
                    logger.info("maintenance: cleaned %d expired sessions, %d old actions", n, m)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("maintenance error: %s", type(exc).__name__)

    # ------------------------------------------------------------------
    # 主循环
    # ------------------------------------------------------------------
    async def tick(self, dt_real: float, force_minutes: int | None = None) -> None:
        if not self.initialized:
            return
        now = time.monotonic()
        s = self.settings

        # 空闲暂停检查
        if s.world_pause_when_idle and not self.world.paused and broadcast_service.online_count == 0:
            if now - self.last_activity > s.world_idle_timeout_seconds:
                await self.pause()
                return
        if self.world.paused:
            return

        if force_minutes is not None:
            minutes = force_minutes
        else:
            self._minute_accumulator += s.world_time_scale * dt_real
            minutes = int(self._minute_accumulator // 60)
            self._minute_accumulator -= minutes * 60
        minutes = min(minutes, 240)  # 防止长时间卡顿后大量补算

        # 实时检查：事件 / 社交
        if now - self._last_event_check >= s.world_event_check_seconds or force_minutes is not None:
            self._last_event_check = now
            await self._check_event()
        if now - self._last_social_check >= min(5.0, max(0.2, s.npc_social_interval_seconds / 4)) or force_minutes is not None:
            self._last_social_check = now
            await self._check_social(force=force_minutes is not None)

        self._outbox = []
        for _ in range(max(0, minutes)):
            self._step_minute()

        self.world.revision += 1
        await self._flush_outbox()
        await self._flush_speech()
        await self._flush_logs()

        # 定期保存
        if now - self._last_save_real >= s.world_save_interval_seconds or force_minutes is not None:
            await self.save()

        # 心跳
        if now - self._last_heartbeat >= 15:
            self._last_heartbeat = now
            await broadcast_service.broadcast("system.heartbeat", {"t": int(time.time()), "revision": self.world.revision},
                                              self.world.revision)

    async def pause(self) -> None:
        if self.world.paused:
            return
        self.world.paused = True
        await self.save()
        await self._broadcast_status()
        logger.info("world paused after idle timeout")

    def _step_minute(self) -> None:
        w = self.world
        w.minute += 1
        if w.minute >= 1440:
            w.minute = 0
            w.day += 1
            self._on_new_day()

        # 天气切换
        if w.abs_minute >= w.weather_until_minute:
            self._change_weather()

        events: list[dict] = []
        active_event = self.event_system.active
        self.npc_system.step(w, self.npcs, active_event, events, self.settings.npc_speed_px_per_tick,
                             memory_cb=self._on_action_memory)
        for e in events:
            if e["type"] == "_log":
                self._pending_logs.append(e["data"])
            else:
                self._outbox.append(e)

        # 时间消息
        self._outbox.append({"type": "world.time", "data": {
            "day": w.day, "hour": w.minute // 60, "minute": w.minute % 60,
            "period": period_of(w.minute // 60), "weather": w.weather,
        }})
        # 合并位置消息
        self._outbox.append({"type": "npc.position", "data": {"npcs": [
            {"id": n.npc_id, "scene_id": n.scene_id, "x": round(n.x, 1), "y": round(n.y, 1),
             "facing": n.facing, "action": n.action} for n in self.npcs.values()
        ]}})

    def _change_weather(self) -> None:
        w = self.world
        new_weather = w.next_weather or self.weather_system.next_weather(w.weather, w.minute // 60)
        if self.event_system.active and self.event_system.active["effects"].get("weather_override"):
            # 事件覆盖期间不切换天气，只顺延
            w.weather_until_minute = self.event_system.active["end_abs"] + 5
            return
        old = w.weather
        w.weather = new_weather
        w.next_weather = self.weather_system.next_weather(new_weather, w.minute // 60, avoid=old)
        w.weather_until_minute = w.abs_minute + self.weather_system.duration_minutes(new_weather)
        w.last_weather_check_minute = w.abs_minute
        if old != new_weather:
            self._outbox.append({"type": "world.weather", "data": {
                "weather": w.weather, "weather_label": weather_label(w.weather), "next_weather": w.next_weather,
                "previous": old,
            }})
            self._pending_news.append({
                "category": "天气", "title": f"天气转为{weather_label(w.weather)}",
                "summary": f"第{w.day}天 {fmt_hm(w.minute)}，小镇天气由{weather_label(old)}转为{weather_label(w.weather)}。",
                "content": "", "event_id": None,
            })
            logger.info("weather changed: %s -> %s", old, w.weather)

    def _on_new_day(self) -> None:
        w = self.world
        w.stats_day = w.day
        w.actions_today = 0
        w.social_today = 0
        w.dialogues_today = 0
        for npc in self.npcs.values():
            npc.today_action_count = 0
            npc.count_day = w.day
        self._pending_news.append({
            "category": "日报", "title": f"霓虹小镇日报 · 第{w.day}天",
            "summary": f"新的一天开始了，今日天气：{weather_label(w.weather)}。",
            "content": f"NEON DAILY · 霓虹小镇日报\n第{w.day}天\n\n【城市】新的一天开始了，居民们陆续出门。\n\n今日天气：{weather_label(w.weather)}",
            "event_id": None,
        })

    # ------------------------------------------------------------------
    # 事件
    # ------------------------------------------------------------------
    async def _check_event(self) -> None:
        w = self.world
        now_abs = w.abs_minute
        ended = self.event_system.maybe_end(w, now_abs)
        if ended is not None:
            await self._on_event_ended(ended)
        if self.event_system.active is None:
            runtime = self.event_system.maybe_start(w, now_abs, self.rng)
            if runtime is not None:
                await self._on_event_started(runtime)

    async def _on_event_started(self, rt: dict) -> None:
        w = self.world
        factory = get_session_factory()
        async with factory() as db:
            row = await repo.add_world_event(
                db, event_id=rt["event_id"], name=rt["name"], status="active",
                announcement=rt["announcement"], effects=json.dumps(rt["effects"], ensure_ascii=False),
                reactions=json.dumps(rt["reactions"], ensure_ascii=False),
                game_day=w.day, start_minute=rt["start_abs"], end_minute=rt["end_abs"],
            )
            rt["db_id"] = row.id
            news = rt.get("news")
            if news:
                await repo.add_news(db, news.get("category", "城市"), news.get("title", rt["name"]),
                                    news.get("summary", ""), rt["announcement"], rt["event_id"], w.day)
            task = rt.get("task")
            if task:
                from app.database.models import Session
                res = await db.execute(select(Session).where(Session.expires_at > utcnow()))
                for sess in res.scalars().all():
                    await repo.add_task(db, sess.id, rt["event_id"], task["title"], task["description"], w.day)
                    await repo.add_message(db, session_id=sess.id, npc_id="system", kind="system",
                                           content=f"新任务：{task['title']}。{task['description']}",
                                           game_day=w.day, game_minute=w.minute)
            # 事件记忆（公共）
            for cid in rt["reactions"]:
                if cid in self.characters:
                    await memory_manager.add_public(db, npc_id=cid, content=f"小镇发生了「{rt['name']}」：{rt['announcement']}",
                                                    importance=6, emotion="curious", tags=["event", rt["event_id"]], game_day=w.day)
            await db.commit()
        self._outbox.append({"type": "world.event_started", "data": self._event_public(rt)})
        logger.info("event started: %s", rt["event_id"])

    async def _on_event_ended(self, rt: dict) -> None:
        w = self.world
        factory = get_session_factory()
        async with factory() as db:
            if rt.get("db_id"):
                await db.execute(update(WorldEvent).where(WorldEvent.id == rt["db_id"]).values(status="ended", ended_at=utcnow()))
            await db.commit()
        self._outbox.append({"type": "world.event_ended", "data": {"id": rt["event_id"], "name": rt["name"]}})
        if "prev_weather" in rt:
            self._outbox.append({"type": "world.weather", "data": {
                "weather": w.weather, "weather_label": weather_label(w.weather), "next_weather": w.next_weather}})
        logger.info("event ended: %s", rt["event_id"])

    def _event_public(self, rt: dict) -> dict:
        w = self.world
        return {
            "id": rt["event_id"], "name": rt["name"], "announcement": rt["announcement"],
            "icon": rt.get("icon", "spark"), "effects": rt["effects"],
            "remaining_minutes": max(0, rt["end_abs"] - w.abs_minute),
        }

    # ------------------------------------------------------------------
    # 社交
    # ------------------------------------------------------------------
    def _load_social_library(self) -> list[dict]:
        path = self.settings.data_dir / "dialogue_fallback" / "social.yaml"
        if not path.exists():
            return []
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return data.get("dialogues", [])

    async def _check_social(self, force: bool = False) -> None:
        w = self.world
        s = self.settings
        now = _now_utc()
        if w.last_social_at is not None:
            last = w.last_social_at
            if last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            if (now - last).total_seconds() < s.npc_social_interval_seconds:
                return
        library = self._load_social_library()
        if not library:
            return
        by_scene: dict[str, list[tuple[NpcRuntime, str, dict]]] = {}
        for cid, npc in self.npcs.items():
            if npc.action not in SOCIAL_OK_ACTIONS or npc.pending_action:
                continue
            if npc.scene_id == "apartment" and npc.action in ("sleep", "rest"):
                continue
            by_scene.setdefault(npc.scene_id, []).append((npc, cid, self.characters[cid]))

        candidates: list[tuple[dict, NpcRuntime, NpcRuntime, dict, dict]] = []
        for scene_id, members in by_scene.items():
            if len(members) < 2:
                continue
            for i in range(len(members)):
                for j in range(i + 1, len(members)):
                    a, aid, achar = members[i]
                    b, bid, bchar = members[j]
                    dist = math.hypot(a.x - b.x, a.y - b.y)
                    limit = 210 if scene_id == "town" else 170
                    if dist > limit:
                        continue
                    for dlg in library:
                        if dlg.get("scene") != scene_id:
                            continue
                        pair = dlg.get("participants", [])
                        if pair == [aid, bid] or pair == [bid, aid]:
                            candidates.append((dlg, a, b, achar, bchar))
        if not candidates:
            return
        dlg, a, b, achar, bchar = self.rng.choice(candidates)
        await self._start_social(dlg, a, b, achar, bchar)

    async def _start_social(self, dlg: dict, a: NpcRuntime, b: NpcRuntime, achar: dict, bchar: dict) -> None:
        w = self.world
        now = _now_utc()
        w.last_social_at = now
        w.social_today += 1
        w.actions_today += 2
        a.today_action_count += 1
        b.today_action_count += 1
        scene_name = self.graph.scenes[a.scene_id]["name"]
        lines = dlg.get("lines", [])
        for npc in (a, b):
            npc.action = "talk"
            npc.action_remaining = 4
            npc.pending_action = None
            npc.pending_target_id = None
            npc.route = []
            npc.reason = f"和{(bchar if npc is a else achar).get('name', '朋友')}聊天"
            npc.decision_source = "rule"
            self._outbox.append({"type": "npc.action", "data": {
                "npc_id": npc.npc_id, "action": "talk", "action_label": action_label("talk"),
                "target_id": npc.target_id, "scene_id": npc.scene_id, "emotion": "happy",
                "reason": npc.reason, "source": "rule", "position": {"x": round(npc.x, 1), "y": round(npc.y, 1)},
            }})
            npc.emotion = "happy"
            self._pending_logs.append({
                "npc_id": npc.npc_id, "action": "talk", "scene_id": npc.scene_id, "target_id": npc.target_id,
                "status": "started", "summary": f"在{scene_name}和{(bchar if npc is a else achar)['name']}聊起了天",
                "emotion": "happy", "speech": "", "game_day": w.day, "game_minute": w.minute,
            })
        # 排队播放对话气泡
        t = time.monotonic() + 0.6
        summary_parts = []
        for speaker_id, text in lines:
            speaker = a if speaker_id == a.npc_id else b
            self._pending_speech.append((t, speaker.npc_id, self.characters[speaker.npc_id]["name"], text))
            summary_parts.append(f"{self.characters[speaker.npc_id]['name']}：{text}")
            t += 2.6
        # 公共关系与记忆
        factory = get_session_factory()
        async with factory() as db:
            await apply_signal(db, session_id="public", source_id=a.npc_id, target_id=b.npc_id, signal="friendly",
                               game_day=w.day, rng=self.rng, public=True)
            await apply_signal(db, session_id="public", source_id=b.npc_id, target_id=a.npc_id, signal="friendly",
                               game_day=w.day, rng=self.rng, public=True)
            await memory_manager.add_public(db, npc_id=a.npc_id,
                                            content=f"我在{scene_name}和{bchar['name']}聊了天：{lines[0][1] if lines else ''}",
                                            importance=4, emotion="happy", tags=["social", b.npc_id], game_day=w.day)
            await memory_manager.add_public(db, npc_id=b.npc_id,
                                            content=f"我在{scene_name}和{achar['name']}聊了天：{lines[0][1] if lines else ''}",
                                            importance=4, emotion="happy", tags=["social", a.npc_id], game_day=w.day)
            await db.commit()

    async def _flush_speech(self) -> None:
        now = time.monotonic()
        remaining = []
        for deliver_at, npc_id, name, text in self._pending_speech:
            if deliver_at <= now:
                npc = self.npcs.get(npc_id)
                if npc is not None:
                    npc.speech = text
                    npc.speech_until = now + 3.2
                await broadcast_service.broadcast("npc.speech", {
                    "npc_id": npc_id, "name": name, "text": text, "duration_ms": 3000, "kind": "social",
                }, self.world.revision)
            else:
                remaining.append((deliver_at, npc_id, name, text))
        self._pending_speech = remaining
        # 清理过期气泡
        for npc in self.npcs.values():
            if npc.speech and npc.speech_until < now:
                npc.speech = ""

    # ------------------------------------------------------------------
    # 记忆与日志回调
    # ------------------------------------------------------------------
    def _on_action_memory(self, npc: NpcRuntime, action: str, spot_name: str) -> None:
        """动作完成时记录公共记忆（由 tick 内同步调用，写库延后到 _flush_logs）。"""
        if action in ("meeting", "attend_meeting", "play_music", "charge", "repair_coffee", "search_cat", "watch_show"):
            self._pending_logs.append({
                "_memory": True, "npc_id": npc.npc_id,
                "content": f"我在{spot_name or '小镇'}完成了「{action_label(action)}」。",
                "importance": 4, "emotion": npc.emotion, "tags": ["action", action],
                "game_day": self.world.day,
            })

    async def _flush_outbox(self) -> None:
        if not self._outbox:
            return
        rev = self.world.revision
        # 合并同类消息，减少推送量
        merged: dict[str, dict] = {}
        order: list[str] = []
        for msg in self._outbox:
            t = msg["type"]
            if t in ("npc.emotion", "npc.action"):
                key = f"{t}:{msg['data'].get('npc_id')}"
                merged[key] = msg
                if key not in order:
                    order.append(key)
            else:
                order.append(f"__{len(order)}")
                merged[f"__{len(order) - 1}"] = msg
        for key in order:
            msg = merged[key]
            await broadcast_service.broadcast(msg["type"], msg["data"], rev)
        self._outbox = []

    async def _flush_logs(self) -> None:
        logs, self._pending_logs = self._pending_logs, []
        news, self._pending_news = self._pending_news, []
        if not logs and not news:
            return
        factory = get_session_factory()
        async with factory() as db:
            for item in logs:
                if item.get("_memory"):
                    await memory_manager.add_public(db, npc_id=item["npc_id"], content=item["content"],
                                                    importance=item["importance"], emotion=item["emotion"],
                                                    tags=item["tags"], game_day=item["game_day"])
                else:
                    await repo.add_action_log(db, item["npc_id"], item["action"], item["scene_id"], item["target_id"],
                                              item["status"], item["summary"], item["emotion"], item["speech"],
                                              item["game_day"], item["game_minute"])
            for n in news:
                await repo.add_news(db, n["category"], n["title"], n["summary"], n["content"], n["event_id"],
                                    self.world.day)
            await db.commit()

    async def _broadcast_status(self) -> None:
        await broadcast_service.broadcast("system.status", {
            "ai_status": self.ai_status(), "ai_mode": self.settings.ai_mode, "paused": self.world.paused,
            "online": broadcast_service.online_count,
        }, self.world.revision)

    def ai_status(self) -> str:
        return "AI Online" if self.settings.llm_ready else "Demo Mode"

    # ------------------------------------------------------------------
    # 持久化
    # ------------------------------------------------------------------
    async def save(self) -> None:
        if not self.initialized:
            return
        w = self.world
        w.updated_at = utcnow()
        factory = get_session_factory()
        async with factory() as db:
            values = w.to_row_dict()
            await db.execute(update(WorldState).where(WorldState.id == 1).values(**values))
            for npc in self.npcs.values():
                d = npc.to_row_dict()
                d["updated_at"] = utcnow()
                await db.execute(update(NpcState).where(NpcState.npc_id == npc.npc_id).values(**d))
            await db.commit()
        self._last_save_real = time.monotonic()
        self._last_persist_revision = w.revision

    # ------------------------------------------------------------------
    # 对外数据
    # ------------------------------------------------------------------
    def _npc_public(self, npc: NpcRuntime) -> dict:
        ch = self.characters[npc.npc_id]
        return {
            "id": npc.npc_id, "name": ch["name"], "scene_id": npc.scene_id,
            "position": {"x": round(npc.x, 1), "y": round(npc.y, 1)},
            "action": npc.action, "action_label": action_label(npc.action), "target_id": npc.target_id,
            "emotion": npc.emotion, "facing": npc.facing, "speech": npc.speech,
        }

    def world_payload(self) -> dict:
        w = self.world
        return {
            "revision": w.revision, "day": w.day, "hour": w.minute // 60, "minute": w.minute % 60,
            "weather": w.weather, "weather_label": weather_label(w.weather), "next_weather": w.next_weather,
            "period": period_of(w.minute // 60), "paused": w.paused,
            "time_scale": self.settings.world_time_scale, "ai_status": self.ai_status(),
            "ai_mode": self.settings.ai_mode,
            "npcs": [self._npc_public(n) for n in self.npcs.values()],
            "active_events": [self._event_public(self.event_system.active)] if self.event_system.active else [],
        }

    def stats_payload(self) -> dict:
        w = self.world
        counts = {"working": 0, "moving": 0, "resting": 0, "socializing": 0, "other": 0}
        for n in self.npcs.values():
            if n.action in ("work", "meeting", "attend_meeting", "use_computer", "play_music", "repair_coffee", "inspect_server"):
                counts["working"] += 1
            elif n.action == "move_to":
                counts["moving"] += 1
            elif n.action in ("rest", "sleep", "charge", "sit"):
                counts["resting"] += 1
            elif n.action == "talk":
                counts["socializing"] += 1
            else:
                counts["other"] += 1
        return {
            "residents": len(self.npcs), **counts,
            "active_events": 1 if self.event_system.active else 0,
            "weather": w.weather, "weather_label": weather_label(w.weather),
            "day": w.day, "hour": w.minute // 60, "minute": w.minute % 60,
            "actions_today": w.actions_today, "social_today": w.social_today,
            "dialogues_today": w.dialogues_today, "ai_status": self.ai_status(),
            "ai_mode": self.settings.ai_mode, "online_visitors": broadcast_service.online_count,
            "llm_enabled": self.settings.llm_ready,
        }

    def schedule_items(self, npc_id: str) -> list[dict]:
        ch = self.characters[npc_id]
        entries = self.npc_system.schedules[npc_id]
        idx, _ = schedule_at(entries, self.world.minute)
        n = len(entries)
        items = []
        for i, e in enumerate(entries):
            spot = self.graph.spot(e["location"])
            if i == idx:
                status = "current"
            elif i < idx:
                status = "done"
            elif i == (idx + 1) % n:
                status = "next"
            else:
                status = "upcoming"
            items.append({
                "time": e["time"], "action": e["action"], "action_label": action_label(e["action"]),
                "location": e["location"], "location_name": spot["name"] if spot else e["location"],
                "scene_id": self.graph.spot_scene(e["location"]) or "town", "status": status,
            })
        return items

    def snapshot_message(self) -> dict:
        return {"type": "world.snapshot", "revision": self.world.revision,
                "data": {"world": self.world_payload(), "stats": self.stats_payload()}}


_engine: WorldEngine | None = None


def get_world_engine() -> WorldEngine:
    global _engine
    if _engine is None:
        _engine = WorldEngine()
    return _engine


def reset_world_engine() -> None:
    global _engine
    _engine = None
