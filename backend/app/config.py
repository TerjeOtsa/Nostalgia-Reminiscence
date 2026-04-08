"""
Application configuration using pydantic-settings.

All configuration is loaded from environment variables with sensible defaults
for local development.
"""

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    app_env: str = "development"
    app_name: str = "memory-revival-platform"
    app_version: str = "1.0.0"
    debug: bool = True
    secret_key: str = "change-me-in-production"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:3000"
    frontend_app_url: str = "http://localhost:3000"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/memory_revival"
    database_sync_url: str = "postgresql://postgres:postgres@localhost:5432/memory_revival"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # S3
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket_name: str = "memory-revival"
    s3_region: str = "us-east-1"

    # Auth
    clerk_secret_key: str = ""
    clerk_publishable_key: str = ""
    clerk_webhook_secret: str = ""
    clerk_frontend_api_url: str = ""
    clerk_jwt_key: str = ""
    clerk_authorized_parties: str = ""

    # Stripe
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_id: str = ""

    # AI
    openai_api_key: str = ""
    replicate_api_token: str = ""
    gemini_api_key: str = ""
    image_polisher_provider: str = "auto"
    image_to_video_provider: str = "auto"
    nanobanana_image_model: str = "gemini-2.5-flash-image"
    veo_video_model: str = "veo-3.1-generate-preview"
    veo_video_aspect_ratio: str = "16:9"
    veo_video_resolution: str = "1080p"
    veo_poll_interval_seconds: int = 10
    veo_timeout_seconds: int = 900

    # File Storage
    max_upload_size_mb: int = 50
    allowed_extensions: str = ".jpg,.jpeg,.png,.tiff,.bmp,.webp"
    upload_dir: str = "./uploads"
    processed_dir: str = "./processed"

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug_flag(cls, value):
        """Accept common non-boolean env values like 'release' or 'development'."""
        if isinstance(value, bool):
            return value

        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on", "debug", "development"}:
                return True
            if normalized in {"0", "false", "no", "off", "release", "production"}:
                return False

        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def allowed_extensions_list(self) -> List[str]:
        return [ext.strip() for ext in self.allowed_extensions.split(",")]

    @property
    def clerk_authorized_parties_list(self) -> List[str]:
        configured = [
            party.strip()
            for party in self.clerk_authorized_parties.split(",")
            if party.strip()
        ]
        defaults = [self.frontend_app_url, *self.cors_origins_list]

        seen: set[str] = set()
        ordered: List[str] = []
        for party in [*configured, *defaults]:
            normalized = party.strip().rstrip("/")
            if normalized and normalized not in seen:
                seen.add(normalized)
                ordered.append(normalized)

        return ordered

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def effective_image_polisher_provider(self) -> str:
        return self._resolve_media_provider(self.image_polisher_provider)

    @property
    def effective_image_to_video_provider(self) -> str:
        return self._resolve_media_provider(self.image_to_video_provider)

    def _resolve_media_provider(self, provider: str) -> str:
        normalized = provider.strip().lower()
        if normalized in {"", "auto"}:
            return "google" if self.gemini_api_key.strip() else "local"
        return normalized


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings."""
    return Settings()
