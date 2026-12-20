"""WebSocket /ws/world：公共世界实时同步（不推送私人记忆与私人对话）。"""
from __future__ import annotations

import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import get_settings
from app.database.connection import get_session_factory
from app.dependencies import verify_ws_origin
from app.services.broadcast_service import broadcast_service
from app.services.session_service import SessionService
from app.simulation.world_engine import get_world_engine

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/world")
async def world_ws(ws: WebSocket):
    settings = get_settings()
    origin = ws.headers.get("origin")
    host = ws.headers.get("host")
    if not verify_ws_origin(origin, host):
        await ws.close(code=4403)
        return
    engine = get_world_engine()
    await engine.initialize()
    engine.touch_activity()

    session_id = None
    token = ws.cookies.get(settings.session_cookie_name)
    if token:
        try:
            factory = get_session_factory()
            async with factory() as db:
                sess = await SessionService(settings).resolve(db, token)
                if sess is not None:
                    session_id = sess.id
        except Exception:
            session_id = None

    conn = await broadcast_service.connect(ws, session_id)
    try:
        await broadcast_service.send_to(conn, engine.snapshot_message())
        await broadcast_service.send_to(conn, {
            "type": "system.status", "revision": engine.world.revision,
            "data": {"ai_status": engine.ai_status(), "ai_mode": settings.ai_mode,
                     "paused": engine.world.paused, "online": broadcast_service.online_count},
        })
        while True:
            raw = await ws.receive_text()
            engine.touch_activity()
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            if msg.get("type") == "ping":
                await broadcast_service.send_to(conn, {"type": "system.heartbeat", "revision": engine.world.revision,
                                                       "data": {"t": msg.get("t"), "pong": True}})
            elif msg.get("type") == "sync":
                await broadcast_service.send_to(conn, engine.snapshot_message())
    except WebSocketDisconnect:
        pass
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.debug("ws error: %s", type(exc).__name__)
    finally:
        broadcast_service.disconnect(conn)
        await engine._broadcast_status() if engine.initialized else None
