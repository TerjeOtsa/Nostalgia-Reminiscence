"""
Story Agent.

Builds warm, human-centered captions from the image analysis so the album feels
more personal even when external LLM services are not configured yet.
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.logging_config import get_logger

logger = get_logger(__name__)

OPENING_LINES = [
    "A tender moment, carried forward with care.",
    "A piece of family history returned to the light.",
    "The feeling of this memory still shines through.",
    "Time touched this photograph, but not the love inside it.",
    "A familiar chapter, gently restored for the next generation.",
    "The quiet warmth of another era, held close again.",
]

DETAIL_LINES = {
    "high": "Its worn edges and faded details have been softened with a gentle hand.",
    "medium": "The marks of time have been eased while the spirit of the image remains.",
    "low": "Its original character is preserved with a light, respectful touch.",
}


class StoryAgent(BaseAgent):
    """Generates captions and narrative fragments for images."""

    name = "story_agent"
    step = PipelineStep.STORY

    async def process(self, state: PipelineState) -> PipelineState:
        """Generate captions and story elements for each image."""
        for idx, image in enumerate(state.images):
            if image.error:
                continue

            caption = _build_caption(image.analysis or {}, idx)
            image.story_caption = caption

            logger.debug("Caption generated", filename=image.filename, caption=caption)

        logger.info("Story generation complete", images=len(state.images))
        return state


def _build_caption(analysis: dict, idx: int) -> str:
    """Build a warm caption from available image analysis."""
    opening = OPENING_LINES[idx % len(OPENING_LINES)]
    damage_level = str(analysis.get("damage_level") or "").lower()
    detail = DETAIL_LINES.get(damage_level, "Its story is preserved with warmth and restraint.")

    notes: list[str] = [opening, detail]

    era = analysis.get("estimated_era")
    if isinstance(era, str) and era:
        notes.append(f"It carries the atmosphere of the {era}.")

    has_faces = analysis.get("has_faces")
    face_count = analysis.get("face_count")
    if has_faces:
        if isinstance(face_count, int) and face_count > 1:
            notes.append("The connection between the people in it still feels immediate and alive.")
        else:
            notes.append("One steady presence stands at the center of the memory.")
    else:
        notes.append("Even without a face, the scene keeps its quiet emotional weight.")

    brightness = analysis.get("brightness")
    if isinstance(brightness, (int, float)) and brightness < 95:
        notes.append("Restored light now brings the softer details back into view.")

    return " ".join(notes)
