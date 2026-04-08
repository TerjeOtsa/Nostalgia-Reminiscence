"""
Restoration Agent.

Responsible for:
- Restoring damaged images
- Removing scratches, noise, damage
- Using analysis results to determine restoration intensity
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.tools.image_processing import restore_image, create_thumbnail
from app.logging_config import get_logger

logger = get_logger(__name__)


class RestorationAgent(BaseAgent):
    """Restores damaged/old images using processing tools."""

    name = "restoration_agent"
    step = PipelineStep.RESTORATION

    async def process(self, state: PipelineState) -> PipelineState:
        """Restore each image based on analysis results."""
        for image in state.images:
            if image.error:
                continue

            try:
                result = await restore_image(
                    image.original_path,
                    analysis=image.analysis,
                )
                image.restored_path = result.output_path
                image.width = result.width
                image.height = result.height

                # Create thumbnail
                thumbnail_path = await create_thumbnail(result.output_path)
                image.thumbnail_path = thumbnail_path

                state.processed_count += 1

                logger.debug("Image restored", filename=image.filename)

            except Exception as e:
                logger.error("Restoration failed for image", filename=image.filename, error=str(e))
                image.error = f"Restoration failed: {str(e)}"
                # Don't stop the pipeline - continue with other images

        restored_count = sum(1 for img in state.images if img.restored_path)
        logger.info("Restoration complete", restored=restored_count, total=len(state.images))

        return state

    async def fallback(self, state: PipelineState) -> PipelineState:
        """Fallback: use original images if restoration fails."""
        logger.warning("Restoration fallback: using original images")
        for image in state.images:
            if not image.restored_path and not image.error:
                image.restored_path = image.original_path
        return state
