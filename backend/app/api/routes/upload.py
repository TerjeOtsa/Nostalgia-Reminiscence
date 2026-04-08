"""
Upload routes - handles file upload and job creation.
"""

import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.session import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.models.job import Job, JobStatus
from app.models.image import Image, ImageStatus
from app.schemas.job import JobResponse
from app.tools.storage import store_file
from app.logging_config import get_logger

logger = get_logger(__name__)
settings = get_settings()
router = APIRouter()


def _validate_file(file: UploadFile) -> None:
    """Validate uploaded file extension and size."""
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must have a filename",
        )
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.allowed_extensions_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not allowed. Allowed: {settings.allowed_extensions_list}",
        )


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def upload_photos(
    files: List[UploadFile] = File(..., description="Photos to upload"),
    title: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    """
    Upload one or more photos and create a processing job.

    Returns the created job with status UPLOADING.
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one file is required",
        )

    if len(files) > 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 50 files per upload",
        )

    # Validate all files first
    for file in files:
        _validate_file(file)

    # Create job
    job = Job(
        id=uuid.uuid4(),
        user_id=user.id,
        status=JobStatus.UPLOADING,
        title=title or f"Memory Album - {len(files)} photos",
        total_images=len(files),
        current_step="uploading",
    )
    db.add(job)
    await db.flush()

    # Upload each file and create image records
    for idx, file in enumerate(files):
        try:
            content = await file.read()

            # Validate file size
            if len(content) > settings.max_upload_size_bytes:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File '{file.filename}' exceeds maximum size of {settings.max_upload_size_mb}MB",
                )

            # Store file (local in dev, S3 in production)
            file_key = f"uploads/{job.id}/{uuid.uuid4()}{Path(file.filename).suffix}"
            stored_url = await store_file(content, file_key, file.content_type or "image/jpeg")

            # Create image record
            image = Image(
                id=uuid.uuid4(),
                job_id=job.id,
                filename=file.filename,
                original_url=stored_url,
                status=ImageStatus.UPLOADED,
                file_size_bytes=len(content),
                sort_order=idx,
            )
            db.add(image)

        except HTTPException:
            raise
        except Exception as e:
            logger.error("File upload failed", filename=file.filename, error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to upload '{file.filename}'",
            )

    # Update job status to pending (ready for processing)
    job.status = JobStatus.PENDING
    job.current_step = "queued"

    # IMPORTANT: Commit BEFORE dispatching to Celery, otherwise the
    # worker picks up the task before the transaction is visible.
    await db.commit()
    await db.refresh(job)

    logger.info(
        "Upload complete",
        job_id=str(job.id),
        file_count=len(files),
        user_id=str(user.id),
    )

    # Trigger the processing workflow (async via Celery)
    from app.workers.tasks import process_job_task
    try:
        process_job_task.delay(str(job.id))
    except Exception as e:
        logger.error("Failed to queue processing job", job_id=str(job.id), error=str(e))
        job.status = JobStatus.FAILED
        job.current_step = "queue_failed"
        job.error_message = "Upload succeeded, but the processing job could not be queued."
        await db.commit()
        await db.refresh(job)

    return JobResponse.model_validate(job)
