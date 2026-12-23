"""FastAPI application entry point for Signal Stack AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router as api_router
from backend.app.core.config import configure_logging, get_settings
from backend.app.core.database import init_db
from backend.app.scheduler.scheduler_manager import scheduler_manager


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    init_db()
    scheduler_manager.start()
    try:
        yield
    finally:
        scheduler_manager.shutdown()


settings = get_settings()

app = FastAPI(
    title="SIGNAL STACK AI — Company Intelligence & Executive Briefing Engine",
    version="2.0.0",
    description=(
        "AI-powered company intelligence platform transforming public & internal business "
        "information into ranked strategic signals and Monday Morning Executive Briefs."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "signal-stack-ai"}
