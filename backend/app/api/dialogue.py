"""对话接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.dialogue import DialogueError, dialogue_service
from app.database.connection import get_db
from app.dependencies import ApiError, get_client_ip, get_optional_session, require_session, verify_same_origin
from app.schemas.common import DialogueRequest, fail, ok

router = APIRouter(prefix="/api/v1/dialogue", tags=["dialogue"])


@router.post("")
async def send_dialogue(payload: DialogueRequest, request: Request, db: AsyncSession = Depends(get_db)):
    verify_same_origin(request)
    sess = await require_session(request, db)
    try:
        data = await dialogue_service.send(
            session_id=sess.id, request_id=payload.request_id, npc_id=payload.npc_id,
            message=payload.message, client_ip=get_client_ip(request),
        )
    except DialogueError as exc:
        return _dialogue_error(exc)
    return ok(data)


def _dialogue_error(exc: DialogueError):
    from fastapi.responses import JSONResponse
    body = fail(exc.code, exc.message)
    if exc.extra:
        body["error"].update(exc.extra)
    return JSONResponse(status_code=exc.status, content=body)


@router.get("/{npc_id}")
async def get_dialogue_history(npc_id: str, request: Request, db: AsyncSession = Depends(get_db)):
    sess = await require_session(request, db)
    from app.simulation.world_engine import get_world_engine
    engine = get_world_engine()
    if npc_id not in engine.characters:
        raise ApiError("NPC_NOT_FOUND", "未找到指定角色", 404)
    messages = await dialogue_service.history(sess.id, npc_id)
    return ok({"npc_id": npc_id, "messages": messages})
