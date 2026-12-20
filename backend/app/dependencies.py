"""FastAPI 依赖：会话解析、同源校验、客户端 IP。"""
from __future__ import annotations

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database.models import Session
from app.services.session_service import SessionService


class ApiError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, extra: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.extra = extra or {}


def get_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def _origin_allowed(origin: str, request: Request) -> bool:
    settings = get_settings()
    if not origin:
        return True
    origin = origin.rstrip("/")
    if origin in settings.allowed_origins:
        return True
    # 同源：Origin 与请求 Host 一致
    host = request.headers.get("host", "")
    if host and origin.split("://")[-1] == host:
        return True
    return False


def verify_same_origin(request: Request) -> None:
    """写操作的同源 / CSRF 防护：校验 Origin / Referer；生产环境缺少来源头时要求自定义头。"""
    settings = get_settings()
    origin = request.headers.get("origin")
    referer = request.headers.get("referer")
    if origin:
        if not _origin_allowed(origin, request):
            raise ApiError("ORIGIN_NOT_ALLOWED", "跨站请求被拒绝", 403)
        return
    if referer:
        if not _origin_allowed(referer, request):
            raise ApiError("ORIGIN_NOT_ALLOWED", "跨站请求被拒绝", 403)
        return
    if settings.is_production and request.headers.get("x-requested-with") != "neon-town":
        raise ApiError("ORIGIN_REQUIRED", "缺少来源校验信息", 403)


def verify_ws_origin(origin: str | None, host: str | None) -> bool:
    settings = get_settings()
    if not origin:
        return not settings.is_production
    origin = origin.rstrip("/")
    if origin in settings.allowed_origins:
        return True
    if host and origin.split("://")[-1] == host:
        return True
    return False


async def get_optional_session(request: Request, db: AsyncSession) -> Session | None:
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        return None
    svc = SessionService(settings)
    sess = await svc.resolve(db, token)
    if sess is not None:
        from app.simulation.world_engine import get_world_engine
        get_world_engine().touch_activity()
    return sess


async def require_session(request: Request, db: AsyncSession) -> Session:
    sess = await get_optional_session(request, db)
    if sess is None:
        raise ApiError("SESSION_REQUIRED", "会话不存在或已过期，请重新进入小镇", 401)
    return sess
