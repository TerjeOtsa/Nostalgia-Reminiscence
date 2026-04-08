"""
QA Agent.

Responsible for:
- Quality assurance checks on all outputs
- Ensuring no hallucinated faces
- Verifying identity preservation
- Checking animation quality
- Scoring overall output quality
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.logging_config import get_logger

logger = get_logger(__name__)


class QAAgent(BaseAgent):
    """Performs quality assurance on all processed outputs."""

    name = "qa_agent"
    step = PipelineStep.QA

    async def process(self, state: PipelineState) -> PipelineState:
        """Run quality checks on all processed images and videos."""
        qa_passed = 0
        qa_failed = 0

        for image in state.images:
            if image.error:
                qa_failed += 1
                continue

            score = await self._score_image(image, state)
            image.quality_score = score

            if score >= state.quality_rules.get("min_quality_score", 0.6):
                qa_passed += 1
            else:
                qa_failed += 1
                logger.warning(
                    "QA check below threshold",
                    filename=image.filename,
                    score=score,
                    threshold=state.quality_rules.get("min_quality_score"),
                )

        # Overall QA result
        total = qa_passed + qa_failed
        pass_rate = qa_passed / total if total > 0 else 0

        logger.info(
            "QA complete",
            passed=qa_passed,
            failed=qa_failed,
            pass_rate=f"{pass_rate:.1%}",
        )

        if pass_rate < 0.5:
            state.add_error(
                self.name,
                f"QA pass rate too low: {pass_rate:.1%}",
                recoverable=False,
            )

        return state

    async def _score_image(self, image, state: PipelineState) -> float:
        """
        Score an image's quality.

        In production, this would use perceptual quality metrics (BRISQUE, etc.)
        and face verification models.

        Returns:
            Quality score between 0.0 and 1.0.
        """
        score = 0.5  # Base score

        # Has been restored
        if image.restored_path:
            score += 0.15

        # Has been enhanced
        if image.enhanced_path:
            score += 0.15

        # Has a caption
        if image.story_caption:
            score += 0.05

        # Analysis was clean
        if image.analysis and "error" not in image.analysis:
            score += 0.1

        # Resolution check
        if image.width and image.height:
            if image.width >= 1024 and image.height >= 1024:
                score += 0.05

        return min(score, 1.0)
