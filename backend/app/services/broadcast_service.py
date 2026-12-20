"""WebSocket 广播服务：只推送公共世界信息，绝不推送私人记忆与私人对话。"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field

from fastapi import WebSocket

logger = logging.getLogger(__name__)


@dataclass
class Connection:
    ws: WebSocket
    session_id: str | None = None
    alive: bool = True
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class BroadcastService:
    def __init__(self) -> None:
        self._connections: dict[int, Connection] = {}
        self._counter = 0

    async def connect(self, ws: WebSocket, session_id: str | None) -> Connection:
        await ws.accept()
        self._counter += 1
        conn = Connection(ws=ws, session_id=session_id)
        self._connections[self._counter] = conn
        return conn

    def disconnect(self, conn: Connection) -> None:
        conn.alive = False
        for cid, c in list(self._connections.items()):
            if c is conn:
                self._connections.pop(cid, None)

    @property
    def online_count(self) -> int:
        return len(self._connections)

    @property
    def active_sessions(self) -> set[str]:
        return {c.session_id for c in self._connections.values() if c.session_id}

    async def send_to(self, conn: Connection, message: dict) -> bool:
        if not conn.alive:
            return False
        text = json.dumps(message, ensure_ascii=False)
        try:
            async with conn.send_lock:
                await conn.ws.send_text(text)
            return True
        except Exception:
            conn.alive = False
            return False

    async def broadcast(self, msg_type: str, data: dict, revision: int | None = None) -> int:
        if not self._connections:
            return 0
        msg: dict = {"type": msg_type, "data": data}
        if revision is not None:
            msg["revision"] = revision
        dead: list[Connection] = []
        for conn in list(self._connections.values()):
            ok = await self.send_to(conn, msg)
            if not ok:
                dead.append(conn)
        for conn in dead:
            self.disconnect(conn)
        return len(self._connections)


broadcast_service = BroadcastService()
