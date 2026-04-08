"""
Enhancement Agent.

Responsible for:
- Enhancing restored images
- Face enhancement
- Color grading
- Final quality boost
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.tools.image_processing import enhance_image, upscale_image
from app.logging_config import get_logger

logger = get_logger(__name__)


class EnhancementAgent(BaseAgent):
    """Enhances restored images for maximum quality."""

    name = "enhancement_agent"
    step = PipelineStep.ENHANCEMENT

    async def process(self, state: PipelineState) -> PipelineState:
        """Enhance each restored image."""
        for image in state.images:
            if image.error or not image.restored_path:
                continue

            try:
                # Enhance the restored image
                result = await enhance_image(image.restored_path)
                image.enhanced_path = result.output_path

                # Upscale if the image is small
                if image.width and image.height:
                    if image.width < 1024 or image.height < 1024:
                        upscale_result = await upscale_image(result.output_path, scale_factor=2)
                        image.enhanced_path = upscale_result.output_path
                        image.width = upscale_result.width
                        image.height = upscale_result.height

                image.is_processed = True
                logger.debug("Image enhanced", filename=image.filename)

            except Exception as e:
                logger.error("Enhancement failed", filename=image.filename, error=str(e))
                # Fallback: use restored version
                image.enhanced_path = image.restored_path
                image.is_processed = True

        enhanced_count = sum(1 for img in state.images if img.enhanced_path)
        logger.info("Enhancement complete", enhanced=enhanced_count, total=len(state.images))

        return state

    async def fallback(self, state: PipelineState) -> PipelineState:
        """Fallback: use restored images without enhancement."""
        logger.warning("Enhancement fallback: using restored images")
        for image in state.images:
            if not image.enhanced_path and image.restored_path:
                image.enhanced_path = image.restored_path
                image.is_processed = True
        return state
