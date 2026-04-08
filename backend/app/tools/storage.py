"""
File storage tool.

Handles storing and retrieving files from local storage (dev) or S3 (production).
Uses an adapter pattern so the interface remains consistent regardless of backend.
"""

import os
from pathlib import Path
from typing import Optional

import aiofiles

from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger(__name__)
settings = get_settings()


def resolve_storage_path(path_or_url: str) -> str:
    """Resolve a public file URL or relative path to a local filesystem path."""
    normalized = path_or_url.replace("\\", "/")

    if normalized.startswith("/files/uploads/"):
        relative = normalized[len("/files/uploads/"):]
        primary = Path(settings.upload_dir) / relative
        if primary.exists():
            return str(primary)
        return str(Path(settings.upload_dir) / "uploads" / relative)
    if normalized.startswith("/files/processed/"):
        return str(Path(settings.processed_dir) / normalized[len("/files/processed/"):])

    return path_or_url


async def store_file(
    content: bytes,
    key: str,
    content_type: str = "application/octet-stream",
) -> str:
    """
    Store a file and return its URL/path.

    In development: writes to local filesystem.
    In production: uploads to S3.

    Args:
        content: File bytes.
        key: Storage key / path (e.g., 'uploads/job-id/image.jpg').
        content_type: MIME type of the file.

    Returns:
        URL or path to the stored file.
    """
    if settings.is_development:
        return await _store_local(content, key)
    else:
        return await _store_s3(content, key, content_type)


async def get_file_url(key: str, expires_in: int = 3600) -> str:
    """
    Get a URL to access a stored file.

    Args:
        key: Storage key / path.
        expires_in: URL expiration in seconds (S3 presigned URLs).

    Returns:
        Accessible URL.
    """
    if settings.is_development:
        return f"/files/{key}"
    else:
        return await _get_s3_presigned_url(key, expires_in)


async def read_file(key: str) -> bytes:
    """
    Read a file's contents from storage.

    Args:
        key: Storage key / path.

    Returns:
        File content as bytes.
    """
    if settings.is_development:
        return await _read_local(key)
    else:
        return await _read_s3(key)


# ---------------------------------------------------------------------------
# Local storage (development)
# ---------------------------------------------------------------------------

async def _store_local(content: bytes, key: str) -> str:
    """Store file to local filesystem and return a servable URL path."""
    file_path = Path(settings.upload_dir) / key
    file_path.parent.mkdir(parents=True, exist_ok=True)

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    logger.debug("Stored file locally", path=str(file_path), size=len(content))
    # Return a URL path that the static-file mount can serve.
    return f"/files/uploads/{key}"


async def _read_local(key: str) -> bytes:
    """Read file from local filesystem."""
    file_path = Path(settings.upload_dir) / key
    async with aiofiles.open(file_path, "rb") as f:
        return await f.read()


# ---------------------------------------------------------------------------
# S3 storage (production) - uses boto3 sync client in thread pool
# ---------------------------------------------------------------------------

async def _store_s3(content: bytes, key: str, content_type: str) -> str:
    """Store file to S3."""
    import asyncio
    import boto3

    def _upload():
        s3 = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url if settings.s3_endpoint_url else None,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
        )
        s3.put_object(
            Bucket=settings.s3_bucket_name,
            Key=key,
            Body=content,
            ContentType=content_type,
        )
        return f"s3://{settings.s3_bucket_name}/{key}"

    loop = asyncio.get_event_loop()
    url = await loop.run_in_executor(None, _upload)
    logger.debug("Stored file to S3", key=key, size=len(content))
    return url


async def _get_s3_presigned_url(key: str, expires_in: int) -> str:
    """Generate presigned URL for S3 file."""
    import asyncio
    import boto3

    def _generate():
        s3 = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url if settings.s3_endpoint_url else None,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
        )
        return s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.s3_bucket_name, "Key": key},
            ExpiresIn=expires_in,
        )

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _generate)


async def _read_s3(key: str) -> bytes:
    """Read file from S3."""
    import asyncio
    import boto3

    def _download():
        s3 = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url if settings.s3_endpoint_url else None,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
        )
        response = s3.get_object(Bucket=settings.s3_bucket_name, Key=key)
        return response["Body"].read()

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _download)
