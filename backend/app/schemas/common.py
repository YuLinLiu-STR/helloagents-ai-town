"""Pydantic v2 请求/响应模型。"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class ErrorInfo(BaseModel):
    code: str
    message: str


def ok(data: Any = None) -> dict:
    return {"success": True, "data": data, "error": None}


def fail(code: str, message: str) -> dict:
    return {"success": False, "data": None, "error": {"code": code, "message": message}}


# ---- sessions ----
class SessionCreateRequest(BaseModel):
    nickname: str | None = Field(default=None, max_length=16)


# ---- dialogue ----
class DialogueRequest(BaseModel):
    request_id: str = Field(min_length=8, max_length=64)
    npc_id: str = Field(min_length=1, max_length=24)
    message: str = Field(min_length=1, max_length=1000)

    @field_validator("message")
    @classmethod
    def strip_message(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("消息不能为空")
        return v


# ---- interactions ----
class InteractionRequest(BaseModel):
    type: Literal["give_gift", "pet", "quick_action", "talk_hint"]
    npc_id: str = Field(min_length=1, max_length=24)
    item: str | None = Field(default=None, max_length=32)


# ---- world ----
class PositionOut(BaseModel):
    x: float
    y: float


class WorldNPCOut(BaseModel):
    id: str
    name: str
    scene_id: str
    position: PositionOut
    action: str
    action_label: str = ""
    target_id: str | None = None
    emotion: str
    facing: str = "down"
    speech: str = ""


class ActiveEventOut(BaseModel):
    id: str
    name: str
    announcement: str
    icon: str = "spark"
    remaining_minutes: int = 0
    effects: dict = {}


class WorldOut(BaseModel):
    revision: int
    day: int
    hour: int
    minute: int
    weather: str
    weather_label: str
    next_weather: str
    period: str
    paused: bool
    time_scale: int
    ai_status: str
    ai_mode: str
    npcs: list[WorldNPCOut]
    active_events: list[ActiveEventOut]


class WorldStatsOut(BaseModel):
    residents: int
    working: int
    moving: int
    resting: int
    socializing: int
    other: int
    active_events: int
    weather: str
    weather_label: str
    day: int
    hour: int
    minute: int
    actions_today: int
    social_today: int
    dialogues_today: int
    ai_status: str
    ai_mode: str
    online_visitors: int
    llm_enabled: bool


# ---- npc ----
class NPCProfileOut(BaseModel):
    id: str
    name: str
    english_name: str
    age: int
    occupation: str
    theme_color: str
    traits: list[str]
    likes: list[str]
    dislikes: list[str]
    goals: list[str]
    speech_style: str
    is_robot: bool = False
    is_cat: bool = False
    home: str = ""
    workplace: str = ""
    greeting: str = ""


class NPCStateOut(BaseModel):
    scene_id: str
    scene_name: str
    position: PositionOut
    action: str
    action_label: str
    target_id: str | None
    emotion: str
    goal: str
    reason: str
    decision_source: str
    energy: float
    hunger: float
    stress: float
    happiness: float
    social_need: float
    money: float


class NPCOut(BaseModel):
    profile: NPCProfileOut
    state: NPCStateOut


class MemoryOut(BaseModel):
    id: int
    scope: str
    npc_id: str
    memory_type: str
    content: str
    importance: int
    emotion: str
    tags: list[str]
    game_day: int
    created_at: str


class ScheduleItemOut(BaseModel):
    time: str
    action: str
    action_label: str
    location: str
    location_name: str
    scene_id: str
    status: Literal["done", "current", "next", "upcoming"]


class RelationshipOut(BaseModel):
    source_id: str
    target_id: str
    target_name: str = ""
    affection: int
    trust: int
    respect: int
    familiarity: int
    conflict: int
    level: str
    level_index: int
    interactions_count: int = 0
    last_interaction_at: str | None = None


class ActionLogOut(BaseModel):
    time: str
    action: str
    label: str
    status: str
    summary: str
    scene_id: str


class InspectorOut(BaseModel):
    npc_id: str
    name: str
    english_name: str
    occupation: str
    theme_color: str
    online: bool
    profile: NPCProfileOut
    state: NPCStateOut
    schedule: list[ScheduleItemOut]
    memories: list[MemoryOut]
    relationships: list[RelationshipOut]
    player_relationship: RelationshipOut | None = None
    actions: list[ActionLogOut]
    reason: str
    decision_source: str
    today_actions: int
    memory_count: int


class DialogueResponseOut(BaseModel):
    npc_id: str
    reply: str
    emotion: str
    relationship: dict
    changes: dict
    source: str
    memory_saved: bool = False


# ---- event ----
class WorldEventOut(BaseModel):
    id: int
    event_id: str
    name: str
    status: str
    announcement: str
    game_day: int
    start_minute: int
    end_minute: int
    started_at: str
    ended_at: str | None = None
    icon: str = "spark"
