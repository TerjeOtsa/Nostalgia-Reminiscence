"""Album schemas for API response."""

import uuid
from datetime import datetime
from typing import Optional, Any, List

from pydantic import BaseModel

from app.schemas.image import ImageResponse


class AlbumResponse(BaseModel):
    """Full album response for authenticated users."""
    id: uuid.UUID
    job_id: uuid.UUID
    title: str
    description: Optional[str]
    share_token: str
    structure: Any
    is_published: bool
    video_url: Optional[str]
    download_url: Optional[str]
    images: List[ImageResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class AlbumPublicResponse(BaseModel):
    """Public album response accessible via share link."""
    title: str
    description: Optional[str]
    structure: Any
    video_url: Optional[str]
    images: List[ImageResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}
