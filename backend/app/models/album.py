"""
Album model - the final delivered product.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, Boolean, ForeignKey, JSON, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Album(Base):
    """A digital album generated from processed images."""

    __tablename__ = "albums"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), unique=True
    )
    title: Mapped[str] = mapped_column(String(500), default="Memory Album")
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    share_token: Mapped[str] = mapped_column(
        String(64), unique=True, index=True,
        comment="Unique token for sharing via private link"
    )
    structure: Mapped[dict] = mapped_column(
        JSON, default=dict, comment="Album layout and page structure"
    )
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    video_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    download_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    job = relationship("Job", back_populates="album")

    def __repr__(self) -> str:
        return f"<Album {self.title} job={self.job_id}>"
