"""Application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.adapters.auth import DemoIdentityService
from app.adapters.storage import LocalStorage
from app.core.config import Settings, get_settings
from app.core.container import build_services
from app.core.errors import AppError, install_error_handlers
from app.core.middleware import BodyLimitMiddleware, RequestContextMiddleware
from app.modules.auth.router import build_demo_auth_router
from app.modules.auth.router import router as auth_router
from app.modules.chat.router import router as chat_router
from app.modules.demo import build_demo_file_router
from app.modules.documents.router import router as documents_router
from app.modules.jobs.router import router as jobs_router
from app.modules.jobs.worker import Worker
from app.modules.learning.router import router as learning_router
from app.modules.privacy.router import router as privacy_router
from app.modules.quiz.router import router as quiz_router
from app.modules.summaries.router import router as summaries_router
from app.modules.workspaces.router import router as workspaces_router

MODULE_ROUTERS = (
    auth_router,
    workspaces_router,
    documents_router,
    jobs_router,
    chat_router,
    summaries_router,
    quiz_router,
    learning_router,
    privacy_router,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    services = build_services(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logging.getLogger("studyflow").setLevel(logging.INFO)
        # Tests run jobs explicitly, so that their order is deterministic.
        worker = None if settings.app_env == "test" else Worker(services)
        if worker:
            worker.start()
        yield
        if worker:
            worker.stop()
        services.database.dispose()

    app = FastAPI(
        title="StudyFlow AI API",
        version="0.1.0",
        lifespan=lifespan,
        # Interactive documentation loads third-party scripts, so only the schema is served.
        docs_url=None,
        redoc_url=None,
    )
    app.state.services = services
    install_error_handlers(app)
    app.add_middleware(BodyLimitMiddleware, upload_bytes=settings.max_upload_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
        expose_headers=["Retry-After", "X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)

    @app.get("/health/live", tags=["health"])
    def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", tags=["health"])
    def ready() -> dict[str, str]:
        try:
            with services.database.session() as session:
                revision = session.scalar(text("SELECT version_num FROM alembic_version"))
        except SQLAlchemyError:
            raise AppError(503, "not_ready", "Database is unavailable", retry_after=5) from None
        if revision != services.schema_head:
            raise AppError(503, "not_ready", "Database migrations are pending", retry_after=30)
        return {"status": "ready"}

    api = APIRouter(prefix="/api/v1")
    for router in MODULE_ROUTERS:
        api.include_router(router)
    app.include_router(api)

    if isinstance(services.identity, DemoIdentityService):
        app.include_router(build_demo_auth_router(services.identity))
    if isinstance(services.storage, LocalStorage):
        app.include_router(build_demo_file_router(services.storage))
    return app
