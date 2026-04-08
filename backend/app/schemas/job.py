"""Job schemas for API request/response."""

import uuid
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field

from app.models.job import JobStatus


class JobCreate(BaseModel):
    """Request body for creating a new job."""
    title: Optional[str] = Field(None, max_length=500)


class JobResponse(BaseModel):
    """Full job response with all details."""
    id: uuid.UUID
    user_id: uuid.UUID
    status: JobStatus
    title: Optional[str]
    total_images: int
    processed_images: int
    current_step: Optional[str]
    error_message: Optional[str]
    progress_percent: float
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    model_config = {"from_attributes": True}


class JobStatusResponse(BaseModel):
    """Lightweight job status for polling."""
    id: uuid.UUID
    status: JobStatus
    current_step: Optional[str]
    total_images: int
    processed_images: int
    progress_percent: float
    error_message: Optional[str]

    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    """Paginated list of jobs."""
    jobs: List[JobResponse]
    total: int
    page: int
    per_page: int
