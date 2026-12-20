"""动态事件系统：条件检查、互斥、冷却、效果应用与恢复。"""
from __future__ import annotations

import random
from pathlib import Path

import yaml

from app.config import get_settings


class EventSystem:
    def __init__(self):
        self.events: dict[str, dict] = {}
        self.active: dict | None = None
        self.last_ended_abs: dict[str, int] = {}
        self._load()

    def _load(self) -> None:
        directory: Path = get_settings().events_dir
        if not directory.exists():
            return
        for path in sorted(directory.glob("*.yaml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if data and data.get("id"):
                self.events[data["id"]] = data

    # ------------------------------------------------------------------
    def _conditions_ok(self, cfg: dict, world) -> bool:
        cond = cfg.get("conditions") or {}
        hour = world.minute // 60
        min_h = int(cond.get("min_hour", 0))
        max_h = int(cond.get("max_hour", 23))
        if min_h <= max_h:
            if not (min_h <= hour <= max_h):
                return False
        else:  # 跨午夜
            if not (hour >= min_h or hour <= max_h):
                return False
        weather_list = cond.get("weather")
        if weather_list and world.weather not in weather_list:
            return False
        weekdays = cond.get("weekdays")
        if weekdays is not None and ((world.day - 1) % 7) not in weekdays:
            return False
        return True

    def _cooldown_ok(self, cfg: dict, now_abs: int) -> bool:
        last = self.last_ended_abs.get(cfg["id"])
        if last is None:
            return True
        cooldown = int(cfg.get("cooldown_days", 1)) * 1440
        return now_abs - last >= cooldown

    def candidates(self, world, now_abs: int) -> list[dict]:
        out = []
        for cfg in self.events.values():
            if self.active and self.active["event_id"] == cfg["id"]:
                continue
            if not self._conditions_ok(cfg, world):
                continue
            if not self._cooldown_ok(cfg, now_abs):
                continue
            out.append(cfg)
        return out

    def maybe_start(self, world, now_abs: int, rng: random.Random, chance: float = 0.45) -> dict | None:
        """按概率从候选事件中选一个开始，返回运行时事件字典；未触发返回 None。"""
        if self.active is not None:
            return None
        # 事件之间至少间隔 45 游戏分钟，避免连续刷屏
        if self.last_ended_abs and now_abs - max(self.last_ended_abs.values()) < 45:
            return None
        cands = self.candidates(world, now_abs)
        if not cands:
            return None
        if rng.random() > chance:
            return None
        weights = [max(1, int(c.get("weight", 5))) for c in cands]
        cfg = rng.choices(cands, weights=weights, k=1)[0]
        return self.start(world, cfg, now_abs)

    def start(self, world, cfg: dict, now_abs: int) -> dict:
        duration = int(cfg.get("duration_minutes", 30))
        effects = dict(cfg.get("effects") or {})
        runtime = {
            "event_id": cfg["id"], "name": cfg["name"], "icon": cfg.get("icon", "spark"),
            "announcement": cfg.get("announcement", ""), "effects": effects,
            "reactions": dict(cfg.get("npc_reactions") or {}),
            "start_abs": now_abs, "end_abs": now_abs + duration,
            "duration_minutes": duration, "db_id": None,
            "news": cfg.get("news"), "task": cfg.get("task"),
        }
        # 应用世界效果
        if effects.get("weather_override"):
            runtime["prev_weather"] = world.weather
            runtime["prev_weather_until"] = world.weather_until_minute
            world.weather = effects["weather_override"]
            world.weather_until_minute = max(world.weather_until_minute, runtime["end_abs"] + 5)
        world.active_event_id = cfg["id"]
        self.active = runtime
        return runtime

    def maybe_end(self, world, now_abs: int) -> dict | None:
        if self.active is None:
            return None
        if now_abs < self.active["end_abs"]:
            return None
        return self.end(world, now_abs)

    def end(self, world, now_abs: int) -> dict:
        runtime = self.active
        assert runtime is not None
        # 恢复世界状态
        if "prev_weather" in runtime:
            world.weather = runtime["prev_weather"]
            world.weather_until_minute = max(now_abs + 10, runtime.get("prev_weather_until", now_abs + 30))
        world.active_event_id = None
        self.last_ended_abs[runtime["event_id"]] = now_abs
        self.active = None
        return runtime

    def restore(self, active_runtime: dict | None, last_ended: dict[str, int]) -> None:
        self.active = active_runtime
        self.last_ended_abs.update(last_ended)

    def public_active(self, world) -> dict | None:
        if not self.active:
            return None
        now_abs = world.day * 1440 + world.minute
        rt = dict(self.active)
        rt["remaining_minutes"] = max(0, rt["end_abs"] - now_abs)
        return rt
