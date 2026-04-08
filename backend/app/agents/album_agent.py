"""
Album Agent.

Responsible for:
- Building the digital album structure
- Arranging images in the layout
- Including video if available
- Generating share token
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.tools.album_builder import create_album, generate_share_token
from app.logging_config import get_logger

logger = get_logger(__name__)


class AlbumAgent(BaseAgent):
    """Builds the final digital album from processed assets."""

    name = "album_agent"
    step = PipelineStep.ALBUM

    async def process(self, state: PipelineState) -> PipelineState:
        """Build the album structure."""
        # Prepare image data for album builder
        image_data = []
        for image in state.images:
            if image.error:
                continue
            image_data.append({
                "id": image.id,
                "filename": image.filename,
                "original_url": image.original_path,
                "restored_url": image.restored_path,
                "enhanced_url": image.enhanced_path,
                "thumbnail_url": image.thumbnail_path,
                "video_clip_url": image.video_clip_path,
                "story_caption": image.story_caption,
                "quality_score": image.quality_score,
            })

        # Build album
        album_structure = await create_album(
            images=image_data,
            video_url=state.video_url,
            title=f"Memory Album — {len(image_data)} Restored Photos",
        )

        state.album_structure = album_structure
        state.album_share_token = generate_share_token()

        logger.info(
            "Album built",
            pages=len(album_structure.get("pages", [])),
            images=len(image_data),
        )

        return state
