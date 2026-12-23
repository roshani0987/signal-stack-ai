"""Centralized application configuration loaded safely from environment variables."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

# Root of the repository: signal-stack-ai/
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")


class Settings:
    """Application settings with safe defaults for local environments."""

    def __init__(self) -> None:
        self.app_name: str = os.getenv("APP_NAME", "SIGNAL STACK AI")
        self.app_env: str = os.getenv("APP_ENV", "development")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")

        data_dir = PROJECT_ROOT / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "uploads").mkdir(parents=True, exist_ok=True)
        reports_dir = PROJECT_ROOT / "reports" / "generated"
        reports_dir.mkdir(parents=True, exist_ok=True)

        default_db = f"sqlite:///{(data_dir / 'signal_stack.db').as_posix()}"
        self.database_url: str = os.getenv("DATABASE_URL", default_db)
        self.api_base_url: str = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
        self.cors_origins: list[str] = [
            o.strip()
            for o in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
            ).split(",")
            if o.strip()
        ]

        self.ai_provider: str = os.getenv("AI_PROVIDER", "gemini")
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()

        self.request_timeout: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "12"))
        self.max_crawl_pages: int = int(os.getenv("MAX_CRAWL_PAGES_PER_RUN", "25"))
        self.max_upload_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
        self.user_agent: str = os.getenv(
            "USER_AGENT",
            "SignalStackAI/1.0 (+https://github.com/roshani0987/signal-stack-ai; research-bot)",
        )

        self.scheduler_enabled: bool = os.getenv("SCHEDULER_ENABLED", "true").lower() in {"1", "true", "yes"}
        self.scheduler_timezone: str = os.getenv("SCHEDULER_TIMEZONE", "Asia/Kolkata")
        self.weekly_brief_day: str = os.getenv("WEEKLY_BRIEF_DAY", "mon")
        self.weekly_brief_hour: int = int(os.getenv("WEEKLY_BRIEF_HOUR", "7"))
        self.weekly_brief_minute: int = int(os.getenv("WEEKLY_BRIEF_MINUTE", "30"))
        self.monthly_audit_day: int = int(os.getenv("MONTHLY_AUDIT_DAY", "1"))
        self.monthly_audit_hour: int = int(os.getenv("MONTHLY_AUDIT_HOUR", "6"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


# Mutable runtime settings store (never persisted as plain secrets in repo)
_RUNTIME_RANKING_WEIGHTS: dict[str, float] = {
    "source_reliability": 0.14,
    "evidence_strength": 0.12,
    "strategic_relevance": 0.22,
    "business_impact": 0.20,
    "urgency_score": 0.14,
    "recency_score": 0.10,
    "novelty_score": 0.08,
}


def get_runtime_weights() -> dict[str, float]:
    return dict(_RUNTIME_RANKING_WEIGHTS)


def update_runtime_weights(weights: dict[str, float]) -> dict[str, float]:
    for k, v in weights.items():
        if k in _RUNTIME_RANKING_WEIGHTS:
            _RUNTIME_RANKING_WEIGHTS[k] = max(0.0, float(v))
    return dict(_RUNTIME_RANKING_WEIGHTS)


def set_runtime_gemini_config(api_key: str | None = None, model: str | None = None) -> None:
    settings = get_settings()
    if api_key is not None:
        settings.gemini_api_key = api_key.strip()
    if model is not None and model.strip():
        settings.gemini_model = model.strip()


def configure_logging() -> logging.Logger:
    settings = get_settings()
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger("signal_stack")
    if not root_logger.handlers:
        logging.basicConfig(
            level=getattr(logging, settings.log_level.upper(), logging.INFO),
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(log_dir / "signal_stack.log", encoding="utf-8"),
            ],
        )
    return root_logger
