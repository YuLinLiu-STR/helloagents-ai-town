"""游客会话服务：随机会话凭据、同源 Cookie、过期清理。"""
from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.database import repositories as repo
from app.database.models import Session


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(32)


class SessionService:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def create_or_resume(self, db: AsyncSession, cookie_token: str | None, nickname: str | None = None) -> tuple[Session, str, bool]:
        """返回 (会话, 需要写回的 cookie token, 是否恢复)。"""
        now = datetime.now(timezone.utc)
        if cookie_token:
            sess = await repo.get_session_by_token_hash(db, hash_token(cookie_token))
            if sess is not None:
                expires = sess.expires_at
                if expires.tzinfo is None:
                    expires = expires.replace(tzinfo=timezone.utc)
                if expires > now:
                    await repo.touch_session(db, sess, self.settings.session_ttl_hours)
                    if nickname:
                        sess.nickname = nickname.strip()[:16] or sess.nickname
                    await db.flush()
                    return sess, cookie_token, True
                # 过期：清理旧数据后新建
                await repo.delete_session_data(db, sess.id)
        token = new_token()
        session_id = "s_" + uuid.uuid4().hex[:20]
        nick = (nickname or "").strip()[:16] or "旅行者"
        sess = await repo.create_session(db, session_id, hash_token(token), nick, self.settings.session_ttl_hours)
        await db.flush()
        return sess, token, False

    async def resolve(self, db: AsyncSession, cookie_token: str | None) -> Session | None:
        if not cookie_token:
            return None
        sess = await repo.get_session_by_token_hash(db, hash_token(cookie_token))
        if sess is None:
            return None
        expires = sess.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            return None
        return sess
