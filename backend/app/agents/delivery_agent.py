"""
Delivery Agent.

Responsible for:
- Persisting the album to the database
- Generating share/download links
- Sending delivery notification
- Building final output
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.tools.delivery import send_delivery
from app.logging_config import get_logger

logger = get_logger(__name__)


class DeliveryAgent(BaseAgent):
    """Delivers the completed album to the user."""

    name = "delivery_agent"
    step = PipelineStep.DELIVERY

    async def process(self, state: PipelineState) -> PipelineState:
        """Deliver the album and build final output."""
        # Build the final output structure
        images_output = []
        for image in state.images:
            images_output.append({
                "id": image.id,
                "filename": image.filename,
                "original_url": image.original_path,
                "restored_url": image.restored_path,
                "enhanced_url": image.enhanced_path,
                "thumbnail_url": image.thumbnail_path,
                "video_clip_url": image.video_clip_path,
                "caption": image.story_caption,
                "quality_score": image.quality_score,
                "error": image.error,
            })

        videos_output = []
        if state.video_url:
            videos_output.append({
                "type": "cinematic",
                "url": state.video_url,
            })

        # Individual clips
        for image in state.images:
            if image.video_clip_path:
                videos_output.append({
                    "type": "clip",
                    "image_id": image.id,
                    "url": image.video_clip_path,
                })

        state.output = {
            "images": images_output,
            "videos": videos_output,
            "album": state.album_structure or {},
            "share_token": state.album_share_token,
            "status": "completed",
        }

        # Send delivery notification
        if state.user_email:
            album_link = f"/album/shared/{state.album_share_token}"
            await send_delivery(
                email=state.user_email,
                album_link=album_link,
                album_title=state.album_structure.get("pages", [{}])[0].get("title", "Memory Album") if state.album_structure else "Memory Album",
            )

        state.current_step = PipelineStep.COMPLETED

        logger.info(
            "Delivery complete",
            job_id=state.job_id,
            images=len(images_output),
            videos=len(videos_output),
        )

        return state
