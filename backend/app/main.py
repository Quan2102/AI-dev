"""Application factory."""

from fastapi import FastAPI

from app.core.errors import install_error_handlers
from app.core.middleware import RequestContextMiddleware


def create_app() -> FastAPI:
    app = FastAPI(title="StudyFlow AI API", version="0.1.0")
    install_error_handlers(app)
    app.add_middleware(RequestContextMiddleware)

    @app.get("/health/live", tags=["health"])
    def live() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
