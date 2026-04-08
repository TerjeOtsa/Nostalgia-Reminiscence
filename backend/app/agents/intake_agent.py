"""
Intake Agent.

Responsible for:
- Validating uploaded images
- Populating initial image state
- Preparing images for the pipeline
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep, ImageState
from app.logging_config import get_logger
from app.tools.storage import resolve_storage_path

logger = get_logger(__name__)


class IntakeAgent(BaseAgent):
    """Validates and prepares uploaded images for processing."""

    name = "intake_agent"
    step = PipelineStep.INTAKE

    async def process(self, state: PipelineState) -> PipelineState:
        """Validate all images and prepare them for the pipeline."""
        valid_images = []

        for image in state.images:
            try:
                # Verify the file exists and is readable
                from PIL import Image as PILImage
                img = PILImage.open(resolve_storage_path(image.original_path))
                image.width = img.width
                image.height = img.height

                # Basic validation
                if img.width < 50 or img.height < 50:
                    logger.warning(
                        "Image too small, skipping",
                        filename=image.filename,
                        width=img.width,
                        height=img.height,
                    )
                    image.error = "Image too small (minimum 50x50)"
                    continue

                valid_images.append(image)
                logger.debug("Image validated", filename=image.filename)

            except Exception as e:
                logger.error("Image validation failed", filename=image.filename, error=str(e))
                image.error = f"Invalid image: {str(e)}"

        state.images = valid_images
        state.total_images = len(valid_images)
        logger.info(
            "Intake complete",
            valid=len(valid_images),
            total=state.total_images,
        )

        return state
