"""
Job model - represents a photo processing job.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, Enum, ForeignKey, Integer, JSON, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class JobStatus(str, enum.Enum):
    """Job processing status."""
    PENDING = "pending"
    UPLOADING = "uploading"
    ANALYZING = "analyzing"
    RESTORING = "restoring"
    ENHANCING = "enhancing"
    GENERATING_STORY = "generating_story"
    GENERATING_VIDEO = "generating_video"
    QA_CHECK = "qa_check"
    BUILDING_ALBUM = "building_album"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIALLY_COMPLETED = "partially_completed"


class Job(Base):
    """A photo processing job containing multiple images."""

    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus), default=JobStatus.PENDING, index=True
    )
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    total_images: Mapped[int] = mapped_column(Integer, default=0)
    processed_images: Mapped[int] = mapped_column(Integer, default=0)
    current_step: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user = relationship("User", back_populates="jobs")
    images = relationship("Image", back_populates="job", lazy="selectin")
    album = relationship("Album", back_populates="job", uselist=False, lazy="selectin")

    def __repr__(self) -> str:
        return f"<Job {self.id} status={self.status}>"

    @property
    def progress_percent(self) -> float:
        """Calculate processing progress percentage."""
        if self.status in {JobStatus.COMPLETED, JobStatus.PARTIALLY_COMPLETED}:
            return 100.0

        processed_ratio = (
            self.processed_images / self.total_images if self.total_images else 0.0
        )
        current = (self.current_step or "").lower()

        if current in {"restoration", "restoring"}:
            return round(25 + processed_ratio * 20, 1)

        if current in {"enhancement", "enhancing"}:
            return round(45 + processed_ratio * 20, 1)

        step_progress = {
            "queued": 5.0,
            "uploading": 10.0,
            "intake": 12.0,
            "analysis": 18.0,
            "analyzing": 18.0,
            "story": 68.0,
            "generating_story": 68.0,
            "video": 80.0,
            "generating_video": 80.0,
            "qa": 90.0,
            "qa_check": 90.0,
            "album": 95.0,
            "building_album": 95.0,
            "delivery": 98.0,
            "delivering": 98.0,
            "failed": 0.0,
        }

        return step_progress.get(current, round(processed_ratio * 100, 1))
