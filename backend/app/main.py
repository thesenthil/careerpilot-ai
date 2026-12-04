"""FastAPI application factory, middleware, and lifecycle hooks."""

import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.db import async_session_factory
from app.core.exceptions import register_exception_handlers
from app.core.telemetry import configure_logging, get_logger, trace_id_ctx
from app.modules.coding.assessments_analytics import ensure_assessment_definitions_seeded
from app.modules.coding.catalog.seeder import ensure_coding_catalog_seeded
from app.modules.coding.placement import ensure_placement_tracks_seeded
from app.modules.coding.sql_engine import ensure_sql_challenges_seeded
from app.modules.interviews.catalog.seeder import ensure_interview_catalog_seeded
from app.modules.interviews.company_packs import ensure_company_packs_seeded


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Idempotently ensure Phase 5 & Phase 6 catalogs are seeded before live traffic."""
    try:
        async with async_session_factory() as sess:
            await ensure_coding_catalog_seeded(sess)
            await ensure_sql_challenges_seeded(sess)
            await ensure_placement_tracks_seeded(sess)
            await ensure_assessment_definitions_seeded(sess)
            await ensure_interview_catalog_seeded(sess)
            await ensure_company_packs_seeded(sess)
            await sess.commit()
    except SQLAlchemyError:
        # Offline tests override get_db_session or seed on demand cleanly
        pass
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construct and configure the CareerPilot AI FastAPI application."""
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)
    logger = get_logger("careerpilot.api")

    app = FastAPI(
        title=cfg.app_name,
        version="0.1.0",
        description="CareerPilot AI — Modular Monolith API",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "x-trace-id",
            "content-disposition",
            "x-export-parity-score",
            "x-export-parity-passed",
            "x-export-pdf-pages",
        ],
    )

    @app.middleware("http")
    async def trace_and_log_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        incoming_trace = request.headers.get("x-trace-id", "").strip()
        trace_id = incoming_trace or str(uuid.uuid4())
        token = trace_id_ctx.set(trace_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            response.headers["x-trace-id"] = trace_id
            logger.info(
                "http.request",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                latency_ms=elapsed_ms,
            )
            return response
        finally:
            trace_id_ctx.reset(token)

    register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
