"""
Agent state definition.

Defines the shared state that flows through the LangGraph pipeline.
All agents read from and write to this state.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class PipelineStep(str, Enum):
    """Steps in the processing pipeline."""
    INTAKE = "intake"
    ANALYSIS = "analysis"
    RESTORATION = "restoration"
    ENHANCEMENT = "enhancement"
    STORY = "story"
    VIDEO = "video"
    QA = "qa"
    ALBUM = "album"
    DELIVERY = "delivery"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ImageState:
    """State for a single image through the pipeline."""
    id: str
    filename: str
    original_path: str
    restored_path: Optional[str] = None
    enhanced_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    video_clip_path: Optional[str] = None
    analysis: Optional[Dict[str, Any]] = None
    quality_score: Optional[float] = None
    story_caption: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    error: Optional[str] = None
    is_processed: bool = False


@dataclass
class PipelineState:
    """
    Shared state for the entire processing pipeline.

    This is the state object that flows through the LangGraph workflow.
    Each agent reads the relevant fields and writes its output.
    """
    # Job identification
    job_id: str = ""
    user_id: str = ""
    user_email: str = ""

    # Current pipeline position
    current_step: PipelineStep = PipelineStep.INTAKE
    steps_completed: List[str] = field(default_factory=list)

    # Image data
    images: List[ImageState] = field(default_factory=list)
    total_images: int = 0
    processed_count: int = 0

    # Video output
    video_url: Optional[str] = None
    video_generated: bool = False

    # Album output
    album_structure: Optional[Dict[str, Any]] = None
    album_share_token: Optional[str] = None
    album_url: Optional[str] = None

    # Error tracking
    errors: List[Dict[str, Any]] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3

    # Quality rules
    quality_rules: Dict[str, Any] = field(default_factory=lambda: {
        "no_hallucinated_faces": True,
        "no_unrealistic_animation": True,
        "preserve_identity": True,
        "prefer_subtlety": True,
        "min_quality_score": 0.6,
    })

    # Final output
    output: Optional[Dict[str, Any]] = None

    def add_error(self, step: str, message: str, recoverable: bool = True) -> None:
        """Record an error during processing."""
        self.errors.append({
            "step": step,
            "message": message,
            "recoverable": recoverable,
            "retry_count": self.retry_count,
        })

    def to_dict(self) -> Dict[str, Any]:
        """Convert state to a serializable dictionary."""
        return {
            "job_id": self.job_id,
            "current_step": self.current_step.value,
            "steps_completed": self.steps_completed,
            "total_images": self.total_images,
            "processed_count": self.processed_count,
            "video_generated": self.video_generated,
            "errors": self.errors,
            "output": self.output,
        }
