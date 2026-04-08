"""
Celery tasks for background processing.

The main task runs the LangGraph pipeline and updates the database
with results at each step.
"""

import asyncio
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy import create_engine

from app.config import get_settings
from app.workers.celery_app import celery_app
from app.models.job import Job, JobStatus
from app.models.image import Image, ImageStatus
from app.models.album import Album
from app.models.user import User
from app.workflows.pipeline import run_pipeline
from app.agents.state import PipelineStep
from app.logging_config import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Sync engine for Celery tasks (Celery doesn't natively support async)
sync_engine = create_engine(settings.database_sync_url)


def get_sync_session() -> Session:
    """Get a synchronous database session for Celery tasks."""
    return Session(sync_engine)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_job_task(self, job_id: str) -> dict:
    """
    Main processing task - runs the full pipeline for a job.

    This is a Celery task that:
    1. Loads job data from the database
    2. Runs the LangGraph pipeline
    3. Updates the database with results
    4. Handles errors and retries

    Args:
        job_id: UUID of the job to process.

    Returns:
        Result summary dict.
    """
    logger.info("Processing job started", job_id=job_id, task_id=self.request.id)

    session = get_sync_session()

    try:
        # Load job and images
        job = session.execute(select(Job).where(Job.id == job_id)).scalar_one_or_none()
        if not job:
            logger.error("Job not found", job_id=job_id)
            return {"status": "error", "message": "Job not found"}

        # Load user
        user = session.execute(select(User).where(User.id == job.user_id)).scalar_one_or_none()

        # Update job status
        job.status = JobStatus.ANALYZING
        job.current_step = "analyzing"
        session.commit()

        # Prepare image data
        images = session.execute(
            select(Image).where(Image.job_id == job.id).order_by(Image.sort_order)
        ).scalars().all()

        image_data = [
            {
                "id": str(img.id),
                "filename": img.filename,
                "original_path": img.original_url,
            }
            for img in images
        ]

        # Run the pipeline (async in sync context)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        def persist_state(current_state) -> None:
            _sync_job_progress_from_state(session, job, images, current_state)

        try:
            final_state = loop.run_until_complete(
                run_pipeline(
                    job_id=str(job.id),
                    user_id=str(job.user_id),
                    user_email=user.email if user else "",
                    images=image_data,
                    on_state_update=persist_state,
                )
            )
        finally:
            loop.close()

        # Update database with results
        _update_job_from_state(session, job, images, final_state)

        logger.info(
            "Processing job completed",
            job_id=job_id,
            status=final_state.current_step.value,
        )

        return {
            "status": "completed" if final_state.current_step == PipelineStep.COMPLETED else "failed",
            "job_id": job_id,
            "images_processed": final_state.processed_count,
            "errors": len(final_state.errors),
        }

    except Exception as e:
        logger.error("Processing job failed", job_id=job_id, error=str(e))

        # Update job as failed
        try:
            job = session.execute(select(Job).where(Job.id == job_id)).scalar_one_or_none()
            if job:
                job.status = JobStatus.FAILED
                job.error_message = str(e)
                session.commit()
        except Exception:
            session.rollback()

        # Retry if possible
        try:
            self.retry(exc=e)
        except self.MaxRetriesExceededError:
            return {"status": "failed", "job_id": job_id, "error": str(e)}

    finally:
        session.close()


def _update_job_from_state(session: Session, job: Job, db_images, final_state) -> None:
    """Update database records from pipeline state."""
    try:
        # Update images
        state_images = {img.id: img for img in final_state.images}
        for db_image in db_images:
            state_img = state_images.get(str(db_image.id))
            if not state_img:
                continue

            db_image.restored_url = state_img.restored_path
            db_image.enhanced_url = state_img.enhanced_path
            db_image.thumbnail_url = state_img.thumbnail_path
            db_image.video_url = state_img.video_clip_path
            db_image.width = state_img.width
            db_image.height = state_img.height
            db_image.quality_score = state_img.quality_score
            db_image.analysis = state_img.analysis
            db_image.story_caption = state_img.story_caption

            if state_img.error:
                db_image.status = ImageStatus.FAILED
            elif state_img.enhanced_path:
                db_image.status = ImageStatus.COMPLETED
            elif state_img.restored_path:
                db_image.status = ImageStatus.COMPLETED

        # Create album if pipeline produced one
        if final_state.album_structure and final_state.album_share_token:
            album = session.execute(
                select(Album).where(Album.job_id == job.id)
            ).scalar_one_or_none()

            if not album:
                album = Album(
                    job_id=job.id,
                    title=final_state.album_structure.get("pages", [{}])[0].get("title", "Memory Album"),
                    share_token=final_state.album_share_token,
                    structure=final_state.album_structure,
                    is_published=True,
                    video_url=final_state.video_url,
                )
                session.add(album)
            else:
                album.title = final_state.album_structure.get("pages", [{}])[0].get("title", "Memory Album")
                album.share_token = final_state.album_share_token
                album.structure = final_state.album_structure
                album.is_published = True
                album.video_url = final_state.video_url

        # Update job
        if final_state.current_step == PipelineStep.COMPLETED:
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now(timezone.utc)
        elif final_state.errors:
            job.status = JobStatus.PARTIALLY_COMPLETED
            job.error_message = "; ".join(e["message"] for e in final_state.errors[:3])
        else:
            job.status = JobStatus.FAILED

        job.processed_images = sum(1 for img in final_state.images if img.is_processed)
        job.current_step = final_state.current_step.value
        job.metadata_json = final_state.to_dict()

        session.commit()

    except Exception as e:
        logger.error("Failed to update job from state", job_id=str(job.id), error=str(e))
        session.rollback()
        raise


def _sync_job_progress_from_state(session: Session, job: Job, db_images, current_state) -> None:
    """Persist a lightweight in-flight snapshot while the pipeline is running."""
    try:
        state_images = {img.id: img for img in current_state.images}

        for db_image in db_images:
            state_img = state_images.get(str(db_image.id))
            if not state_img:
                continue

            db_image.analysis = state_img.analysis
            db_image.story_caption = state_img.story_caption
            db_image.quality_score = state_img.quality_score
            db_image.width = state_img.width
            db_image.height = state_img.height

            if state_img.restored_path:
                db_image.restored_url = state_img.restored_path
            if state_img.thumbnail_path:
                db_image.thumbnail_url = state_img.thumbnail_path
            if state_img.enhanced_path:
                db_image.enhanced_url = state_img.enhanced_path
            if state_img.video_clip_path:
                db_image.video_url = state_img.video_clip_path

            if state_img.error:
                db_image.status = ImageStatus.FAILED
            elif current_state.current_step == PipelineStep.ENHANCEMENT:
                db_image.status = ImageStatus.ENHANCING
            elif current_state.current_step == PipelineStep.RESTORATION:
                db_image.status = ImageStatus.RESTORING
            elif current_state.current_step == PipelineStep.ANALYSIS:
                db_image.status = ImageStatus.ANALYZING
            elif state_img.is_processed or state_img.enhanced_path or state_img.restored_path:
                db_image.status = ImageStatus.COMPLETED

        job.status = _job_status_from_step(current_state.current_step, current_state.errors)
        job.current_step = current_state.current_step.value
        job.processed_images = sum(1 for img in current_state.images if img.is_processed)
        job.metadata_json = current_state.to_dict()

        if current_state.errors:
            job.error_message = "; ".join(error["message"] for error in current_state.errors[:3])

        session.commit()

    except Exception as error:
        logger.warning(
            "Failed to persist intermediate job progress",
            job_id=str(job.id),
            error=str(error),
        )
        session.rollback()


def _job_status_from_step(step: PipelineStep, errors: list[dict]) -> JobStatus:
    """Map internal pipeline steps onto externally visible job states."""
    if step == PipelineStep.COMPLETED:
        return JobStatus.PARTIALLY_COMPLETED if errors else JobStatus.COMPLETED
    if step == PipelineStep.FAILED:
        return JobStatus.FAILED
    if step == PipelineStep.ANALYSIS:
        return JobStatus.ANALYZING
    if step == PipelineStep.RESTORATION:
        return JobStatus.RESTORING
    if step == PipelineStep.ENHANCEMENT:
        return JobStatus.ENHANCING
    if step == PipelineStep.STORY:
        return JobStatus.GENERATING_STORY
    if step == PipelineStep.VIDEO:
        return JobStatus.GENERATING_VIDEO
    if step == PipelineStep.QA:
        return JobStatus.QA_CHECK
    if step == PipelineStep.ALBUM:
        return JobStatus.BUILDING_ALBUM
    if step == PipelineStep.DELIVERY:
        return JobStatus.DELIVERING
    return JobStatus.PENDING
