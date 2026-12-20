"""SQLAlchemy 2.x ORM 数据模型。"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    nickname: Mapped[str] = mapped_column(String(32), default="旅行者")
    player_scene: Mapped[str] = mapped_column(String(24), default="town")
    player_x: Mapped[float] = mapped_column(Float, default=784.0)
    player_y: Mapped[float] = mapped_column(Float, default=836.0)
    energy: Mapped[int] = mapped_column(Integer, default=80)
    credit: Mapped[int] = mapped_column(Integer, default=120)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class WorldState(Base):
    __tablename__ = "world_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    revision: Mapped[int] = mapped_column(Integer, default=0)
    day: Mapped[int] = mapped_column(Integer, default=1)
    minute: Mapped[int] = mapped_column(Integer, default=1110)  # 距 00:00 的分钟数
    weather: Mapped[str] = mapped_column(String(20), default="clear")
    next_weather: Mapped[str] = mapped_column(String(20), default="light_rain")
    weather_until_minute: Mapped[int] = mapped_column(Integer, default=0)  # 绝对分钟
    paused: Mapped[bool] = mapped_column(Boolean, default=False)
    active_event_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    stats_day: Mapped[int] = mapped_column(Integer, default=1)
    actions_today: Mapped[int] = mapped_column(Integer, default=0)
    social_today: Mapped[int] = mapped_column(Integer, default=0)
    dialogues_today: Mapped[int] = mapped_column(Integer, default=0)
    last_social_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_event_check_minute: Mapped[int] = mapped_column(Integer, default=0)
    last_weather_check_minute: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class NpcState(Base):
    __tablename__ = "npc_states"

    npc_id: Mapped[str] = mapped_column(String(24), primary_key=True)
    scene_id: Mapped[str] = mapped_column(String(24), default="town")
    x: Mapped[float] = mapped_column(Float, default=0.0)
    y: Mapped[float] = mapped_column(Float, default=0.0)
    target_x: Mapped[float] = mapped_column(Float, default=0.0)
    target_y: Mapped[float] = mapped_column(Float, default=0.0)
    action: Mapped[str] = mapped_column(String(32), default="idle")
    target_id: Mapped[str | None] = mapped_column(String(48), nullable=True)
    pending_action: Mapped[str | None] = mapped_column(String(32), nullable=True)
    pending_target_id: Mapped[str | None] = mapped_column(String(48), nullable=True)
    emotion: Mapped[str] = mapped_column(String(24), default="neutral")
    goal: Mapped[str] = mapped_column(String(120), default="")
    reason: Mapped[str] = mapped_column(String(200), default="")
    decision_source: Mapped[str] = mapped_column(String(24), default="rule")
    energy: Mapped[float] = mapped_column(Float, default=70.0)
    hunger: Mapped[float] = mapped_column(Float, default=30.0)
    stress: Mapped[float] = mapped_column(Float, default=30.0)
    happiness: Mapped[float] = mapped_column(Float, default=65.0)
    social_need: Mapped[float] = mapped_column(Float, default=40.0)
    money: Mapped[float] = mapped_column(Float, default=1000.0)
    action_remaining: Mapped[int] = mapped_column(Integer, default=0)  # 剩余游戏分钟
    action_started_minute: Mapped[int] = mapped_column(Integer, default=0)  # 绝对分钟
    path: Mapped[str] = mapped_column(Text, default="[]")  # JSON [[x,y],...]
    schedule_index: Mapped[int] = mapped_column(Integer, default=-1)
    today_action_count: Mapped[int] = mapped_column(Integer, default=0)
    count_day: Mapped[int] = mapped_column(Integer, default=1)
    social_cooldown_until: Mapped[int] = mapped_column(Integer, default=0)  # 绝对分钟
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class NpcAction(Base):
    __tablename__ = "npc_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    npc_id: Mapped[str] = mapped_column(String(24), index=True)
    action: Mapped[str] = mapped_column(String(32))
    scene_id: Mapped[str] = mapped_column(String(24), default="town")
    target_id: Mapped[str | None] = mapped_column(String(48), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="started")  # started/completed/failed/cancelled
    summary: Mapped[str] = mapped_column(String(200), default="")
    emotion: Mapped[str] = mapped_column(String(24), default="neutral")
    speech: Mapped[str] = mapped_column(String(200), default="")
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    game_minute: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    __table_args__ = (Index("ix_npc_actions_npc_created", "npc_id", "created_at"),)


class Memory(Base):
    __tablename__ = "memories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope: Mapped[str] = mapped_column(String(12), default="private")  # private / public
    session_id: Mapped[str] = mapped_column(String(40), default="public", index=True)
    npc_id: Mapped[str] = mapped_column(String(24), index=True)
    memory_type: Mapped[str] = mapped_column(String(16), default="episodic")
    content: Mapped[str] = mapped_column(String(400))
    importance: Mapped[int] = mapped_column(Integer, default=5)
    emotion: Mapped[str] = mapped_column(String(24), default="neutral")
    tags: Mapped[str] = mapped_column(String(200), default="[]")
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_memories_session_npc_created", "session_id", "npc_id", "created_at"),
    )


class Relationship(Base):
    __tablename__ = "relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(40), default="public")  # public 表示 NPC 间公共关系
    source_id: Mapped[str] = mapped_column(String(24))
    target_id: Mapped[str] = mapped_column(String(24))
    affection: Mapped[int] = mapped_column(Integer, default=20)
    trust: Mapped[int] = mapped_column(Integer, default=15)
    respect: Mapped[int] = mapped_column(Integer, default=25)
    familiarity: Mapped[int] = mapped_column(Integer, default=10)
    conflict: Mapped[int] = mapped_column(Integer, default=0)
    interactions_count: Mapped[int] = mapped_column(Integer, default=0)
    daily_delta: Mapped[int] = mapped_column(Integer, default=0)
    daily_delta_day: Mapped[int] = mapped_column(Integer, default=0)
    last_signal: Mapped[str] = mapped_column(String(24), default="")
    last_interaction_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("session_id", "source_id", "target_id", name="uq_relationship"),
        Index("ix_relationships_session_source_target", "session_id", "source_id", "target_id"),
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(40), index=True)
    npc_id: Mapped[str] = mapped_column(String(24), index=True)
    role: Mapped[str] = mapped_column(String(12))  # user / assistant
    content: Mapped[str] = mapped_column(String(600))
    emotion: Mapped[str] = mapped_column(String(24), default="neutral")
    source: Mapped[str] = mapped_column(String(16), default="demo")
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    game_minute: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    __table_args__ = (
        Index("ix_conversations_session_npc_created", "session_id", "npc_id", "created_at"),
    )


class WorldEvent(Base):
    __tablename__ = "world_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(40), index=True)
    name: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(12), default="active")  # active / ended
    announcement: Mapped[str] = mapped_column(String(300), default="")
    effects: Mapped[str] = mapped_column(Text, default="{}")
    reactions: Mapped[str] = mapped_column(Text, default="{}")
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    start_minute: Mapped[int] = mapped_column(Integer, default=0)
    end_minute: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(40), index=True)
    npc_id: Mapped[str] = mapped_column(String(24), default="system")
    kind: Mapped[str] = mapped_column(String(16), default="chat")  # chat / system / initiative
    content: Mapped[str] = mapped_column(String(400))
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    game_minute: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class PlayerTask(Base):
    __tablename__ = "player_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(40), index=True)
    task_key: Mapped[str] = mapped_column(String(60), default="")
    title: Mapped[str] = mapped_column(String(80))
    description: Mapped[str] = mapped_column(String(240), default="")
    status: Mapped[str] = mapped_column(String(12), default="active")  # active / done
    progress: Mapped[int] = mapped_column(Integer, default=0)
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WorldNews(Base):
    __tablename__ = "world_news"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(20), default="城市")
    title: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str] = mapped_column(String(300), default="")
    content: Mapped[str] = mapped_column(Text, default="")
    event_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class LlmUsage(Base):
    __tablename__ = "llm_usage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model: Mapped[str] = mapped_column(String(80), default="")
    call_type: Mapped[str] = mapped_column(String(24), default="dialogue")
    session_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    used_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class ProcessedRequest(Base):
    __tablename__ = "processed_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(40))
    request_id: Mapped[str] = mapped_column(String(64))
    response_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        UniqueConstraint("session_id", "request_id", name="uq_processed_request"),
    )


class NpcDiary(Base):
    __tablename__ = "npc_diaries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    npc_id: Mapped[str] = mapped_column(String(24), index=True)
    session_id: Mapped[str] = mapped_column(String(40), default="public")  # public 或私人会话
    content: Mapped[str] = mapped_column(Text)
    game_day: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SchemaMigration(Base):
    __tablename__ = "schema_migrations"

    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
