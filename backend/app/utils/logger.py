"""日志工具：默认不记录完整聊天内容。"""
from __future__ import annotations

import logging
import sys

from app.config import get_settings


def setup_logging() -> None:
    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
        root.addHandler(handler)
    root.setLevel(level)
    logging.getLogger("uvicorn.access").setLevel(level)


def log_chat(logger: logging.Logger, prefix: str, content: str) -> None:
    """仅在 LOG_CHAT_CONTENT=true 时输出聊天内容，否则只输出长度。"""
    if get_settings().log_chat_content:
        logger.info("%s %s", prefix, content)
    else:
        logger.debug("%s <%d chars>", prefix, len(content))
