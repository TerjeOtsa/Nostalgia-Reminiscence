"""Image schemas for API response."""

import uuid
from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel

from app.models.image import ImageStatus


class ImageResponse(BaseModel):
    """Image response with all URLs and metadata."""
    id: uuid.UUID
    job_id: uuid.UUID
    filename: str
    original_url: str
    restored_url: Optional[str]
    enhanced_url: Optional[str]
    thumbnail_url: Optional[str]
    video_url: Optional[str]
    status: ImageStatus
    width: Optional[int]
    height: Optional[int]
    quality_score: Optional[float]
    analysis: Optional[Any]
    story_caption: Optional[str]
    sort_order: int
    created_at: datetime

    model_config = {"from_attributes": True}
