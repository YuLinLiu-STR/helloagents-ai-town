"""游客会话接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import repositories as repo
from app.database.connection import get_db
from app.dependencies import ApiError, get_optional_session, verify_same_origin
from app.schemas.common import SessionCreateRequest, ok
from app.services.session_service import SessionService
from app.simulation.world_engine import get_world_engine

router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])

WELCOME_SYSTEM = "欢迎来到霓虹小镇。你可以自由探索街道与建筑，和居民聊天，也可以随时切换到观察模式看看大家在做什么。"
WELCOME_SUMMER = "欢迎光临～我是夏葵，猫咪咖啡厅的老板。路过的话进来坐坐呀，今天有新品试饮！"
DEFAULT_TASKS = [
    ("greet_resident", "和一位居民打个招呼", "走近任何一位居民，按 E 交谈。"),
    ("visit_cafe", "去猫咪咖啡厅看看", "从主街进入猫咪咖啡厅，找夏葵点一杯咖啡。"),
    ("observe_town", "观察小镇的日常", "切换到 OBSERVE 模式，看看居民们正在做什么。"),
]


def _player_payload(sess) -> dict:
    return {"scene_id": sess.player_scene, "x": sess.player_x, "y": sess.player_y,
            "energy": sess.energy, "credit": sess.credit}


@router.post("")
async def create_or_resume_session(request: Request, response: Response, body: SessionCreateRequest | None = None,
                                   db: AsyncSession = Depends(get_db)):
    verify_same_origin(request)
    settings = get_settings()
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()
    svc = SessionService(settings)
    token = request.cookies.get(settings.session_cookie_name)
    nickname = body.nickname if body else None
    sess, new_token, resumed = await svc.create_or_resume(db, token, nickname)
    if not resumed:
        # 新会话：欢迎消息、初始任务
        await repo.add_message(db, session_id=sess.id, npc_id="system", content=WELCOME_SYSTEM, kind="system",
                               game_day=engine.world.day, game_minute=engine.world.minute)
        await repo.add_message(db, session_id=sess.id, npc_id="summer", content=WELCOME_SUMMER, kind="initiative",
                               game_day=engine.world.day, game_minute=engine.world.minute)
        for key, title, desc in DEFAULT_TASKS:
            await repo.add_task(db, sess.id, key, title, desc, engine.world.day)
    await db.commit()
    response.set_cookie(
        key=settings.session_cookie_name, value=new_token, httponly=True,
        secure=bool(settings.session_cookie_secure and settings.is_production) or settings.session_cookie_secure,
        samesite="lax", max_age=settings.session_ttl_hours * 3600, path="/",
    )
    return ok({
        "session_id": sess.id, "nickname": sess.nickname, "resumed": resumed,
        "expires_at": sess.expires_at.isoformat() if sess.expires_at else None,
        "ttl_hours": settings.session_ttl_hours, "player": _player_payload(sess),
        "privacy": {
            "chat_retention": f"私人对话与记忆随会话保存，{settings.session_ttl_hours} 小时后自动清理。",
            "third_party": "启用真实大模型时，对话内容会发送至配置的第三方模型服务。",
            "disclaimer": "AI 生成内容可能存在错误，请勿输入真实身份等敏感信息。",
        },
    })


@router.delete("/current")
async def delete_current_session(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    verify_same_origin(request)
    settings = get_settings()
    sess = await get_optional_session(request, db)
    if sess is None:
        raise ApiError("SESSION_REQUIRED", "没有可删除的会话", 401)
    await repo.delete_session_data(db, sess.id)
    await db.commit()
    response.delete_cookie(settings.session_cookie_name, path="/")
    return ok({"deleted": True})
