"""
Album builder tool.

Constructs a digital album structure from processed images and videos.
Generates the album JSON structure that the frontend renders.
"""

import secrets
import uuid
from typing import List, Optional, Dict, Any

from app.logging_config import get_logger

logger = get_logger(__name__)


def generate_share_token() -> str:
    """Generate a unique share token for album access."""
    return secrets.token_urlsafe(32)


async def create_album(
    images: List[Dict[str, Any]],
    video_url: Optional[str] = None,
    title: str = "Memory Album",
    description: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Build a digital album structure from processed images.

    Creates a JSON structure that defines the album layout,
    including pages, image placements, and optional video.

    Args:
        images: List of image data dicts with URLs and metadata.
        video_url: Optional cinematic video URL.
        title: Album title.
        description: Album description.

    Returns:
        Album structure dictionary.
    """
    try:
        pages = []
        album_description = description or _build_album_description(images)

        # Cover page
        cover_image = images[0] if images else None
        pages.append({
            "type": "cover",
            "title": title,
            "description": album_description,
            "image": cover_image.get("enhanced_url") or cover_image.get("original_url") if cover_image else None,
        })

        # Video page (if available)
        if video_url:
            pages.append({
                "type": "video",
                "title": "Your Memories in Motion",
                "description": "A short keepsake film woven from the photographs in this collection.",
                "video_url": video_url,
            })

        # Image pages - arrange in grid layout
        # 2 images per page for a clean layout
        for i in range(0, len(images), 2):
            page_images = images[i:i + 2]
            pages.append({
                "type": "gallery",
                "layout": "side_by_side" if len(page_images) == 2 else "single",
                "images": [
                    {
                        "id": img.get("id"),
                        "original_url": img.get("original_url"),
                        "restored_url": img.get("restored_url"),
                        "enhanced_url": img.get("enhanced_url"),
                        "thumbnail_url": img.get("thumbnail_url"),
                        "caption": img.get("story_caption", ""),
                    }
                    for img in page_images
                ],
            })

        # Before/After comparison page
        if images:
            comparison_images = images[:min(4, len(images))]
            pages.append({
                "type": "before_after",
                "title": "The Restoration Journey",
                "comparisons": [
                    {
                        "before": img.get("original_url"),
                        "after": img.get("enhanced_url") or img.get("restored_url"),
                        "caption": img.get("story_caption", ""),
                    }
                    for img in comparison_images
                    if img.get("original_url")
                ],
            })

        structure = {
            "version": "1.0",
            "pages": pages,
            "theme": "heirloom",
            "music": None,
            "total_images": len(images),
        }

        logger.info("Album created", title=title, pages=len(pages), images=len(images))
        return structure

    except Exception as e:
        logger.error("Album creation failed", error=str(e))
        raise


def _build_album_description(images: List[Dict[str, Any]]) -> str:
    """Create a warm album description from the image captions."""
    captions = [img.get("story_caption") for img in images if img.get("story_caption")]
    if captions:
        return (
            "A keepsake collection of restored memories, gathered with tenderness "
            f"and care. {captions[0]}"
        )
    return "A keepsake collection of restored memories, lovingly prepared to be revisited and shared."
