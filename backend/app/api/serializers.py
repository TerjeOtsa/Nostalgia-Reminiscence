"""
Helpers for converting ORM models into API responses with public media URLs.
"""

from pathlib import Path
from typing import Any

from app.config import get_settings
from app.models.album import Album
from app.models.image import Image
from app.schemas.album import AlbumPublicResponse, AlbumResponse
from app.schemas.image import ImageResponse

settings = get_settings()

_UPLOAD_PREFIX = "/files/uploads"
_PROCESSED_PREFIX = "/files/processed"
_MEDIA_FIELDS = {
    "image",
    "video_url",
    "original_url",
    "restored_url",
    "enhanced_url",
    "thumbnail_url",
    "video_clip_url",
    "before",
    "after",
    "download_url",
}


def resolve_media_url(value: str | None) -> str | None:
    """Convert a stored path into a frontend-loadable URL when possible."""
    if not value:
        return value

    normalized = value.strip().replace("\\", "/")
    if not normalized:
        return None

    if normalized.startswith(("http://", "https://", "data:", "blob:")):
        return normalized

    if normalized.startswith("/files/uploads/"):
        relative = normalized[len("/files/uploads/"):]
        primary = Path(settings.upload_dir) / relative
        if primary.exists():
            return normalized

        fallback = Path(settings.upload_dir) / "uploads" / relative
        if fallback.exists() and not relative.startswith("uploads/"):
            return f"/files/uploads/uploads/{relative}"

        return normalized

    if normalized.startswith("/files/processed/"):
        return normalized

    upload_root = Path(settings.upload_dir).resolve()
    processed_root = Path(settings.processed_dir).resolve()
    candidate = Path(value)

    if candidate.is_absolute():
        resolved = candidate.resolve()
        for root, prefix in ((upload_root, _UPLOAD_PREFIX), (processed_root, _PROCESSED_PREFIX)):
            try:
                relative = resolved.relative_to(root)
                return f"{prefix}/{relative.as_posix()}"
            except ValueError:
                continue

    normalized = normalized.lstrip("/")
    upload_dir = Path(settings.upload_dir).as_posix().lstrip("./").rstrip("/")
    processed_dir = Path(settings.processed_dir).as_posix().lstrip("./").rstrip("/")

    if normalized.startswith(f"{upload_dir}/"):
        return f"{_UPLOAD_PREFIX}/{normalized[len(upload_dir) + 1:]}"

    if normalized.startswith(f"{processed_dir}/"):
        return f"{_PROCESSED_PREFIX}/{normalized[len(processed_dir) + 1:]}"

    return value


def resolve_media_payload_urls(value: Any) -> Any:
    """Recursively normalize media paths inside album JSON structures."""
    if isinstance(value, list):
        return [resolve_media_payload_urls(item) for item in value]

    if isinstance(value, dict):
        resolved: dict[str, Any] = {}
        for key, item in value.items():
            if key in _MEDIA_FIELDS and isinstance(item, str):
                resolved[key] = resolve_media_url(item)
            else:
                resolved[key] = resolve_media_payload_urls(item)
        return resolved

    return value


def serialize_image(image: Image) -> ImageResponse:
    """Serialize an image model with normalized public URLs."""
    return ImageResponse(
        id=image.id,
        job_id=image.job_id,
        filename=image.filename,
        original_url=resolve_media_url(image.original_url) or image.original_url,
        restored_url=resolve_media_url(image.restored_url),
        enhanced_url=resolve_media_url(image.enhanced_url),
        thumbnail_url=resolve_media_url(image.thumbnail_url),
        video_url=resolve_media_url(image.video_url),
        status=image.status,
        width=image.width,
        height=image.height,
        quality_score=image.quality_score,
        analysis=image.analysis,
        story_caption=image.story_caption,
        sort_order=image.sort_order,
        created_at=image.created_at,
    )


def serialize_album(album: Album, images: list[Image]) -> AlbumResponse:
    """Serialize a private album response."""
    return AlbumResponse(
        id=album.id,
        job_id=album.job_id,
        title=album.title,
        description=album.description,
        share_token=album.share_token,
        structure=resolve_media_payload_urls(album.structure),
        is_published=album.is_published,
        video_url=resolve_media_url(album.video_url),
        download_url=resolve_media_url(album.download_url),
        images=[serialize_image(image) for image in images],
        created_at=album.created_at,
    )


def serialize_public_album(album: Album, images: list[Image]) -> AlbumPublicResponse:
    """Serialize a public album response."""
    return AlbumPublicResponse(
        title=album.title,
        description=album.description,
        structure=resolve_media_payload_urls(album.structure),
        video_url=resolve_media_url(album.video_url),
        images=[serialize_image(image) for image in images],
        created_at=album.created_at,
    )
