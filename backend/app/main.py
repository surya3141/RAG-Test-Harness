"""
RAG Test Harness — FastAPI Application
Main application entry point with lifespan management.
"""

import asyncio
import logging
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.config import get_settings
from app.database import init_db, engine
from app.tracing import setup_tracing
from app.services.notifications import manager as ws_manager

# ── Structured Logging ────────────────────────────────────────
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.add_log_level,
        structlog.dev.ConsoleRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()
settings = get_settings()


# ── Lifespan ──────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # ── Startup ──
    logger.info("Starting RAG Test Harness", env=settings.app_env)

    if settings.app_env == "development":
        await init_db()
        logger.info("Database tables created")

    redis_task = asyncio.create_task(ws_manager.start_redis_listener())

    logger.info("RAG Test Harness started successfully")
    yield

    # ── Shutdown ──
    logger.info("Shutting down RAG Test Harness")
    await ws_manager.stop_redis_listener()
    redis_task.cancel()
    await engine.dispose()
    logger.info("Shutdown complete")


# ── Create App ────────────────────────────────────────────────
app = FastAPI(
    title="RAG Test Harness",
    description="""
    **RAG Test Harness** — Comprehensive RAG Evaluation Framework

    Automate the evaluation of Retrieval-Augmented Generation (RAG) AI flows with:
    - **Test Set Management**: Define test sets with queries, expected answers, and failure rules
    - **Automated Evaluation**: Run grounding, correctness, refusal, tool accuracy, and hallucination checks
    - **Quality Gates**: Block releases if quality metrics drop below thresholds
    - **Diff Views**: Detailed diffs highlighting changes and failure points
    - **CI/CD Integration**: Pre-deployment testing with automated pipelines
    - **Trend Analysis**: Historical quality trend tracking
    """,
    version="1.0.0",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Tracing ──────────────────────────────────────────────────
setup_tracing(app=app)

# ── Register API Routers ─────────────────────────────────────
from app.api import (
    auth_router,
    test_sets_router,
    test_cases_router,
    evaluations_router,
    results_router,
    quality_gates_router,
    dashboard_router,
    notifications_router,
)

prefix = settings.api_v1_prefix
app.include_router(auth_router, prefix=prefix)
app.include_router(test_sets_router, prefix=prefix)
app.include_router(test_cases_router, prefix=prefix)
app.include_router(evaluations_router, prefix=prefix)
app.include_router(results_router, prefix=prefix)
app.include_router(quality_gates_router, prefix=prefix)
app.include_router(dashboard_router, prefix=prefix)
app.include_router(notifications_router)


# ── Health Checks ────────────────────────────────────────────
@app.get("/health")
async def health_check():
    """Basic liveness check."""
    return {"status": "healthy", "service": "rag-test-harness"}


@app.get("/ready")
async def readiness_check():
    """Readiness check — verifies database and Redis connectivity."""
    checks = {"database": False, "redis": False}

    # Database check
    try:
        from sqlalchemy import text
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        pass

    # Redis check
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.redis_url)
        await r.ping()
        await r.close()
        checks["redis"] = True
    except Exception:
        pass

    all_ready = all(checks.values())
    return {
        "status": "ready" if all_ready else "degraded",
        "checks": checks,
    }
