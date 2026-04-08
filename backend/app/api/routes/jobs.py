"""
Job routes - job status, listing, and management.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api.dependencies import get_current_user
from app.api.serializers import serialize_image
from app.models.user import User
from app.models.job import Job
from app.models.image import Image
from app.schemas.job import JobResponse, JobStatusResponse, JobListResponse
from app.schemas.image import ImageResponse
from app.logging_config import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("", response_model=JobListResponse)
async def list_jobs(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobListResponse:
    """List all jobs for the current user."""
    offset = (page - 1) * per_page

    # Count total
    count_query = select(func.count(Job.id)).where(Job.user_id == user.id)
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Fetch page
    query = (
        select(Job)
        .where(Job.user_id == user.id)
        .order_by(Job.created_at.desc())
        .offset(offset)
        .limit(per_page)
    )
    result = await db.execute(query)
    jobs = result.scalars().all()

    return JobListResponse(
        jobs=[JobResponse.model_validate(j) for j in jobs],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobStatusResponse:
    """Get lightweight job status for polling."""
    job = await _get_user_job(db, job_id, user.id)
    return JobStatusResponse.model_validate(job)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    """Get full job details."""
    job = await _get_user_job(db, job_id, user.id)
    return JobResponse.model_validate(job)


@router.get("/{job_id}/images", response_model=list[ImageResponse])
async def get_job_images(
    job_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ImageResponse]:
    """Get all images for a job."""
    job = await _get_user_job(db, job_id, user.id)
    result = await db.execute(
        select(Image)
        .where(Image.job_id == job.id)
        .order_by(Image.sort_order)
    )
    images = result.scalars().all()
    return [serialize_image(img) for img in images]


async def _get_user_job(db: AsyncSession, job_id: uuid.UUID, user_id: uuid.UUID) -> Job:
    """Fetch a job ensuring it belongs to the user."""
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.user_id == user_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found",
        )
    return job
