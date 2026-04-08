"""
Album routes - album viewing, sharing, and downloads.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api.dependencies import get_current_user
from app.api.serializers import serialize_album, serialize_public_album
from app.models.user import User
from app.models.job import Job
from app.models.album import Album
from app.models.image import Image
from app.schemas.album import AlbumResponse, AlbumPublicResponse
from app.logging_config import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/job/{job_id}", response_model=AlbumResponse)
async def get_album_by_job(
    job_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlbumResponse:
    """Get album details by job ID for the current user."""
    result = await db.execute(
        select(Album)
        .join(Job, Album.job_id == Job.id)
        .where(Album.job_id == job_id, Job.user_id == user.id)
    )
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Album not found",
        )

    images = await _get_album_images(db, album.job_id)
    return serialize_album(album, images)


@router.get("/{album_id}", response_model=AlbumResponse)
async def get_album(
    album_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AlbumResponse:
    """Get album details for authenticated user."""
    result = await db.execute(
        select(Album)
        .join(Job, Album.job_id == Job.id)
        .where(Album.id == album_id, Job.user_id == user.id)
    )
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Album not found",
        )

    images = await _get_album_images(db, album.job_id)
    return serialize_album(album, images)


@router.get("/shared/{share_token}", response_model=AlbumPublicResponse)
async def get_shared_album(
    share_token: str,
    db: AsyncSession = Depends(get_db),
) -> AlbumPublicResponse:
    """Get album via public share link - no auth required."""
    result = await db.execute(
        select(Album).where(Album.share_token == share_token, Album.is_published == True)  # noqa: E712
    )
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Album not found or not published",
        )

    images = await _get_album_images(db, album.job_id)
    return serialize_public_album(album, images)


@router.get("/download/{album_id}")
async def download_album(
    album_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get download link for the album."""
    result = await db.execute(
        select(Album)
        .join(Job, Album.job_id == Job.id)
        .where(Album.id == album_id, Job.user_id == user.id)
    )
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Album not found",
        )

    if not album.download_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Download not yet available",
        )

    return {"download_url": album.download_url}


async def _get_album_images(db: AsyncSession, job_id: uuid.UUID) -> list[Image]:
    """Fetch all images for a specific album job."""
    img_result = await db.execute(
        select(Image)
        .where(Image.job_id == job_id)
        .order_by(Image.sort_order)
    )
    return list(img_result.scalars().all())
