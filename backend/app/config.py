"""应用配置：所有环境变量均在此定义并生效。"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ---- Application ----
    app_name: str = "NeonTown"
    app_env: str = "development"
    debug: bool = True
    site_address: str = ":8080"
    public_origin: str = "http://localhost:8080"

    # ---- Database ----
    database_url: str = f"sqlite+aiosqlite:///{(BACKEND_DIR / 'data' / 'town.db').as_posix()}"

    # ---- LLM ----
    llm_enabled: bool = False
    llm_provider: str = "openai_compatible"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_temperature: float = 0.75
    llm_max_tokens: int = 256
    llm_timeout_seconds: int = 20
    llm_max_concurrency: int = 3
    # 可选：每百万 token 单价（未配置时不展示费用估算）
    llm_input_price_per_million: float | None = None
    llm_output_price_per_million: float | None = None

    # ---- Cost / Rate limits ----
    llm_daily_request_limit: int = 300
    llm_daily_input_token_limit: int = 400000
    llm_daily_output_token_limit: int = 80000
    session_chat_per_minute: int = 6
    session_chat_per_hour: int = 50
    ip_chat_per_minute: int = 12
    max_message_length: int = 300

    # ---- World simulation ----
    world_mode: str = "shared_demo"
    world_time_scale: int = 60
    world_tick_interval_seconds: float = 1.0
    world_pause_when_idle: bool = True
    world_idle_timeout_seconds: int = 300
    world_save_interval_seconds: int = 60
    npc_social_interval_seconds: int = 180
    npc_plan_interval_seconds: int = 300
    world_initial_day: int = 1
    world_initial_hour: int = 18
    world_initial_minute: int = 30
    world_initial_weather: str = "clear"
    world_weather_check_seconds: int = 30
    world_event_check_seconds: int = 20
    world_action_retention_days: int = 7
    npc_speed_px_per_tick: float = 26.0

    # ---- Sessions ----
    session_ttl_hours: int = 24
    session_cookie_secure: bool = False
    session_cookie_name: str = "neon_session"

    # ---- Logging ----
    log_level: str = "INFO"
    log_chat_content: bool = False

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in ("production", "prod")

    @property
    def llm_ready(self) -> bool:
        return bool(self.llm_enabled and self.llm_api_key and self.llm_base_url and self.llm_model)

    @property
    def ai_mode(self) -> str:
        """llm = 真实大模型可用；demo = 预设演示模式。"""
        return "llm" if self.llm_ready else "demo"

    @property
    def characters_dir(self) -> Path:
        return BACKEND_DIR / "data" / "characters"

    @property
    def events_dir(self) -> Path:
        return BACKEND_DIR / "data" / "events"

    @property
    def prompts_dir(self) -> Path:
        return BACKEND_DIR / "prompts"

    @property
    def data_dir(self) -> Path:
        return BACKEND_DIR / "data"

    @property
    def allowed_origins(self) -> set[str]:
        origins = {self.public_origin.rstrip("/")}
        if not self.is_production:
            origins.update({
                "http://localhost:8080", "http://127.0.0.1:8080",
                "http://localhost:8000", "http://127.0.0.1:8000",
                "http://localhost:5173", "http://127.0.0.1:5173",
                "http://localhost:3000", "http://127.0.0.1:3000",
            })
        return origins


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
