"""FastAPI application entry point for the Sakhie backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.session import engine, init_db
from app.providers.sarvam_http import SarvamHttpClient


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = custom_settings or get_settings()
    configure_logging(settings.log_level)
    logger = get_logger("sakhie.app")

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting %s (env=%s, mock_mode=%s)",
            settings.app_name,
            settings.app_env,
            settings.sakhie_mock_mode,
        )
        if settings.app_env != "production":
            init_db(engine)
        else:
            logger.info("Production environment: run 'alembic upgrade head' for schema migrations.")
        sarvam_client: SarvamHttpClient | None = None
        if not settings.sakhie_mock_mode:
            sarvam_client = SarvamHttpClient(settings=settings)
        app_instance.state.sarvam_http_client = sarvam_client
        try:
            yield
        finally:
            if sarvam_client is not None:
                await sarvam_client.aclose()
            logger.info("Shutting down %s", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description=(
            "Backend API for Sakhie, a multilingual voice-first AI companion "
            "for elderly users powered by Sarvam AI."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "microphone=(), geolocation=()")
        return response

    register_exception_handlers(app)
    app.include_router(api_router)
    return app


app = create_app()
