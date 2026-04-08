"""
Analysis Agent.

Responsible for:
- Analyzing each image's condition
- Detecting damage, noise, faces
- Determining processing strategy per image
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.tools.image_processing import analyze_image
from app.logging_config import get_logger

logger = get_logger(__name__)


class AnalysisAgent(BaseAgent):
    """Analyzes images to determine restoration strategy."""

    name = "analysis_agent"
    step = PipelineStep.ANALYSIS

    async def process(self, state: PipelineState) -> PipelineState:
        """Analyze each image and store results."""
        for image in state.images:
            if image.error:
                continue

            analysis = await analyze_image(image.original_path)
            image.analysis = analysis
            image.width = analysis.get("width", image.width)
            image.height = analysis.get("height", image.height)

            logger.debug(
                "Image analyzed",
                filename=image.filename,
                damage=analysis.get("damage_level"),
                faces=analysis.get("has_faces"),
            )

        analyzed_count = sum(1 for img in state.images if img.analysis and "error" not in img.analysis)
        logger.info("Analysis complete", analyzed=analyzed_count, total=len(state.images))

        return state
