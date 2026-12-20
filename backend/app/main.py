"""FastAPI 应用入口。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.agents.agent_manager import agent_manager
from app.api import dialogue, events, health, npcs, relationships, sessions, websocket, world
from app.config import get_settings
from app.database.connection import dispose_engine, init_db
from app.dependencies import ApiError
from app.schemas.common import fail
from app.simulation.world_engine import get_world_engine, reset_world_engine
from app.utils.logger import setup_logging

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 64 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    await init_db()
    engine = get_world_engine()
    await engine.initialize()
    await engine.start()
    await agent_manager.ensure_ready()
    logger.info("%s started (env=%s, ai_mode=%s)", settings.app_name, settings.app_env, settings.ai_mode)
    try:
        yield
    finally:
        await engine.stop()
        await dispose_engine()
        reset_world_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="NEON TOWN API", version="1.0.0", docs_url="/api/docs" if not settings.is_production else None,
                  redoc_url=None, openapi_url="/api/openapi.json" if not settings.is_production else None,
                  lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Requested-With"],
    )

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        # 限制请求体长度
        cl = request.headers.get("content-length")
        if cl and cl.isdigit() and int(cl) > MAX_BODY_BYTES:
            return JSONResponse(status_code=413, content=fail("PAYLOAD_TOO_LARGE", "请求体过大"))
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        return response

    @app.exception_handler(ApiError)
    async def api_error_handler(_request: Request, exc: ApiError):
        body = fail(exc.code, exc.message)
        if exc.extra:
            body["error"].update(exc.extra)
        return JSONResponse(status_code=exc.status, content=body)

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content=fail("INVALID_REQUEST", "请求参数格式不正确"))

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(_request: Request, exc: StarletteHTTPException):
        code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
        msg = "接口不存在" if exc.status_code == 404 else "请求无法完成"
        return JSONResponse(status_code=exc.status_code, content=fail(code, msg))

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception):
        logger.exception("unhandled error: %s", type(exc).__name__)
        return JSONResponse(status_code=500, content=fail("INTERNAL_ERROR", "服务器内部错误，请稍后再试"))

    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(world.router)
    app.include_router(npcs.router)
    app.include_router(dialogue.router)
    app.include_router(relationships.router)
    app.include_router(events.router)
    app.include_router(websocket.router)

    # 本地开发时可直接托管 Web 导出产物（生产环境由 Caddy 提供静态文件）
    web_dir = Path(__file__).resolve().parents[2] / "build" / "web"
    if (web_dir / "index.html").exists():
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web")

    return app


app = create_app()
