"""
FastAPI application entry point.

Sets up the application, middleware, and routes.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.logging_config import get_logger, setup_logging
from app.api import router as api_router
from app.db.session import init_db

logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown."""
    # Startup
    setup_logging("DEBUG" if settings.debug else "INFO")
    logger.info("Starting Memory Revival Platform", version=settings.app_version)

    # Ensure upload/processed directories exist
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.processed_dir).mkdir(parents=True, exist_ok=True)

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    yield

    # Shutdown
    logger.info("Shutting down Memory Revival Platform")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Memory Revival Platform",
        description="AI-powered photo restoration and cinematic memory creation",
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routes
    app.include_router(api_router, prefix="/api/v1")

    # Static file serving for dev (uploads & processed images)
    if settings.is_development:
        uploads_path = Path(settings.upload_dir).resolve()
        processed_path = Path(settings.processed_dir).resolve()
        uploads_path.mkdir(parents=True, exist_ok=True)
        processed_path.mkdir(parents=True, exist_ok=True)
        app.mount("/files/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")
        app.mount("/files/processed", StaticFiles(directory=str(processed_path)), name="processed")
        logger.info(
            "Static file serving enabled",
            uploads=str(uploads_path),
            processed=str(processed_path),
        )

    return app


app = create_app()
