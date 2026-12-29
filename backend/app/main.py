"""ClauseClear FastAPI application entry point."""

import asyncio
import logging
import time

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.status import (
    HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_422_UNPROCESSABLE_ENTITY,
    HTTP_429_TOO_MANY_REQUESTS,
    HTTP_500_INTERNAL_SERVER_ERROR,
)

from app.config import settings, validate_production_settings
from app.api import (
    auth,
    health,
    ingestion,
    analysis,
    chat,
    comparison,
    history,
    report,
    documents,
    shares,
    watches,
    preferences,
)
from app.models.user import User  # noqa: F401  (ensures users table is registered)
from app.models.share import AnalysisShare  # noqa: F401
from app.models.watch import WatchedDocument, WatchEvent  # noqa: F401
from app.models.preference import ReportPreference  # noqa: F401
from app.middleware.errors import ErrorHandlingMiddleware
from app.middleware.rate_limiting import RateLimitingMiddleware
from app.services.metrics_service import (
    record_request,
    record_analysis,
    record_ingestion,
    set_active_analyses,
    set_total_analyses,
    set_total_documents,
    metrics_output,
)
from app.database.base import dispose_engine


class MetricsMiddleware:
    """Middleware to record request metrics for Prometheus."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope["method"]
        path = scope["path"]
        start_time = time.time()

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status = str(message["status"])
                duration = time.time() - start_time
                record_request(method, path, status, duration)
            await send(message)

        await self.app(scope, receive, send_wrapper)


app = FastAPI(
    title="ClauseClear",
    description="AI-Powered Terms & Conditions Analyzer",
    version="1.0.0",
)

# CORS (restricted to configured origins).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Rate limiting (after CORS).
app.add_middleware(RateLimitingMiddleware)

# Metrics middleware (after rate limiting).
app.add_middleware(MetricsMiddleware)

# Global error handling (outermost business-logic wrapper).
app.add_middleware(ErrorHandlingMiddleware)

# Routers.
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(ingestion.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(comparison.router, prefix="/api")
app.include_router(history.router, prefix="/api")
app.include_router(report.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(shares.router, prefix="/api")
app.include_router(watches.router, prefix="/api")
app.include_router(preferences.router, prefix="/api")


def _error_shape(status_code: int, code: str, message: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
        headers=headers or {},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return _error_shape(exc.status_code, _code_for_status(exc.status_code), str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return _error_shape(
        HTTP_422_UNPROCESSABLE_ENTITY,
        "validation_error",
        "Request validation failed",
    )


@app.exception_handler(500)
async def internal_exception_handler(request: Request, exc: Exception):
    return _error_shape(HTTP_500_INTERNAL_SERVER_ERROR, "internal_error", "An internal error occurred")


def _code_for_status(status_code: int) -> str:
    return {
        HTTP_400_BAD_REQUEST: "bad_request",
        HTTP_404_NOT_FOUND: "not_found",
        HTTP_409_CONFLICT: "conflict",
        HTTP_422_UNPROCESSABLE_ENTITY: "validation_error",
        HTTP_429_TOO_MANY_REQUESTS: "rate_limited",
        HTTP_500_INTERNAL_SERVER_ERROR: "internal_error",
    }.get(status_code, "error")


@app.on_event("startup")
def on_startup():
    from app.database.base import Base, engine

    if settings.app_env == "production":
        # Use Alembic migrations in production for safe schema evolution.
        try:
            from alembic import command
            from alembic.config import Config
            import os

            alembic_cfg = Config(
                os.path.join(os.path.dirname(__file__), "..", "alembic.ini")
            )
            command.upgrade(alembic_cfg, "head")
        except Exception as exc:  # pragma: no cover
            print(f"[ClauseClear] Alembic migration failed: {exc}")
            Base.metadata.create_all(bind=engine)
    else:
        # Idempotent table creation for development and testing.
        try:
            Base.metadata.create_all(bind=engine)
        except Exception:  # pragma: no cover - best-effort; Alembic manages prod schema
            pass

    # Log production configuration warnings.
    for warning in validate_production_settings(settings):
        print(f"[ClauseClear CONFIG WARNING] {warning}")


@app.on_event("shutdown")
def on_shutdown():
    dispose_engine()


_watch_scheduler_task: asyncio.Task | None = None


@app.on_event("startup")
async def start_watch_scheduler():
    global _watch_scheduler_task
    if not settings.watch_scheduler_enabled:
        return
    if _watch_scheduler_task is not None and not _watch_scheduler_task.done():
        return
    from app.services.watch_scheduler import run_watch_scheduler

    _watch_scheduler_task = asyncio.create_task(
        run_watch_scheduler(
            interval_seconds=settings.watch_scheduler_interval_seconds,
            email_enabled=settings.watch_scheduler_email,
            limit=settings.watch_scheduler_limit,
        )
    )
    logging.getLogger("clauseclear.watch_scheduler").info(
        "Hosted watch scheduler enabled (every %ss).",
        settings.watch_scheduler_interval_seconds,
    )


@app.on_event("shutdown")
async def stop_watch_scheduler():
    global _watch_scheduler_task
    if _watch_scheduler_task is None:
        return
    _watch_scheduler_task.cancel()
    try:
        await _watch_scheduler_task
    except asyncio.CancelledError:
        pass
    _watch_scheduler_task = None


@app.get("/", tags=["root"])
def root():
    return {
        "service": settings.app_name,
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/metrics", tags=["monitoring"])
def metrics():
    """Prometheus metrics endpoint."""
    output, content_type = metrics_output()
    return PlainTextResponse(content=output, media_type=content_type)
