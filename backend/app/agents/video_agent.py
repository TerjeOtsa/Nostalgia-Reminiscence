"""
Video Agent.

Responsible for:
- Creating cinematic video sequences from images
- Applying Ken Burns / subtle motion effects
- Building the final memory video
"""

from app.agents.base import BaseAgent
from app.agents.state import PipelineState, PipelineStep
from app.tools.video_generation import generate_video, animate_image
from app.logging_config import get_logger

logger = get_logger(__name__)


class VideoAgent(BaseAgent):
    """Creates cinematic videos from processed images."""

    name = "video_agent"
    step = PipelineStep.VIDEO

    async def process(self, state: PipelineState) -> PipelineState:
        """Generate video clips and the final cinematic video."""
        # Collect all enhanced images for video
        image_paths = []
        for image in state.images:
            if image.error:
                continue
            # Use best available version
            path = image.enhanced_path or image.restored_path or image.original_path
            if path:
                image_paths.append(path)

        if not image_paths:
            logger.warning("No images available for video generation")
            return state

        # Generate individual clips (for future per-image video download)
        generated_clip_paths: list[str] = []
        for image in state.images:
            if image.error:
                continue
            path = image.enhanced_path or image.restored_path
            if path:
                try:
                    clip_path = await animate_image(
                        path,
                        effect="ken_burns",
                        duration_seconds=3,
                        caption=image.story_caption,
                    )
                    image.video_clip_path = clip_path
                    generated_clip_paths.append(clip_path)
                except Exception as e:
                    logger.warning("Clip generation failed", filename=image.filename, error=str(e))

        # Generate the full cinematic video
        try:
            video_path = await generate_video(
                image_paths=image_paths,
                title=f"Memory Album",
                captions=[
                    image.story_caption or image.filename
                    for image in state.images
                    if not image.error
                ],
                subtitle="A keepsake film from restored memories",
                clip_paths=generated_clip_paths or None,
            )
            state.video_url = video_path
            state.video_generated = True
            logger.info("Video generated", path=video_path, image_count=len(image_paths))

        except Exception as e:
            logger.error("Full video generation failed", error=str(e))
            fallback_clip = next(
                (image.video_clip_path for image in state.images if image.video_clip_path),
                None,
            )
            if fallback_clip:
                state.video_url = fallback_clip
                state.video_generated = True
                logger.warning(
                    "Using first generated clip as fallback cinematic video",
                    path=fallback_clip,
                )
            else:
                state.add_error(self.name, f"Video generation failed: {str(e)}")

        return state

    async def fallback(self, state: PipelineState) -> PipelineState:
        """Fallback: skip video, album will be image-only."""
        logger.warning("Video fallback: album will be slideshow only")
        state.video_generated = False
        state.video_url = None
        return state
