"""
Google Gemini / Veo media integrations.

Provides a single place to wire Nano Banana image editing and Veo image-to-video
generation into the existing restoration pipeline.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from PIL import Image
from google import genai
from google.genai import types

from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger(__name__)
settings = get_settings()


class GoogleMediaError(RuntimeError):
    """Raised when a Google media generation request fails."""


@dataclass
class NanobananaEditResult:
    """Normalized result from a Nano Banana image edit request."""

    image: Image.Image
    notes: list[str]
    model: str


def image_polisher_enabled() -> bool:
    """Return True when image polishing should use Google models."""
    return (
        settings.effective_image_polisher_provider == "google"
        and bool(settings.gemini_api_key.strip())
    )


def video_provider_enabled() -> bool:
    """Return True when image-to-video should use Veo."""
    return (
        settings.effective_image_to_video_provider == "google"
        and bool(settings.gemini_api_key.strip())
    )


def build_restore_prompt(analysis: Optional[dict[str, Any]] = None) -> str:
    """Create a restoration-focused Nano Banana edit prompt."""
    image_notes: list[str] = []
    if analysis:
        damage_level = analysis.get("damage_level")
        brightness = analysis.get("brightness")
        contrast = analysis.get("contrast")
        if damage_level:
            image_notes.append(f"Damage level appears {damage_level}.")
        if brightness is not None:
            image_notes.append(f"Estimated brightness is {brightness}.")
        if contrast is not None:
            image_notes.append(f"Estimated contrast is {contrast}.")

    context = " ".join(image_notes).strip()
    if context:
        context = f"Context: {context}"

    return (
        "Using the provided old family photograph, restore it with a premium archival touch. "
        "Repair scratches, dust, creases, fading, color shifts, and mild blur while preserving the exact people, "
        "facial features, skin texture, pose, clothing, jewelry, background, crop, lighting direction, and era. "
        "Keep the composition unchanged and photorealistic. Avoid plastic skin, modern restyling, invented details, "
        "extra people, text, or dramatic scene changes. Return a natural restored photograph that still feels like "
        "the original memory, only cleaner and healthier. "
        f"{context}"
    ).strip()


def build_enhance_prompt() -> str:
    """Create an enhancement-focused Nano Banana edit prompt."""
    return (
        "Using the provided restored family photograph, gently polish it for a keepsake album. "
        "Improve clarity, tonal balance, contrast, color fidelity, and fine detail while keeping the exact people, "
        "facial features, skin texture, clothing, hairstyle, background, and historical authenticity unchanged. "
        "Aim for a beautiful premium print finish. Avoid oversharpening, fake HDR, plastic skin, aggressive color shifts, "
        "extra text, new objects, or any reimagining of the scene."
    )


def build_veo_prompt(caption: Optional[str] = None, effect: str = "ken_burns") -> str:
    """Create a cinematic Veo prompt from a still family photo."""
    motion_map = {
        "ken_burns": "a subtle cinematic push-in with barely perceptible parallax",
        "zoom_in": "a gentle slow push-in toward the emotional center of the frame",
        "pan_left": "a graceful lateral camera glide from right to left",
    }
    motion = motion_map.get(effect, motion_map["ken_burns"])
    mood = (
        f'The emotional tone should echo this memory caption: "{caption.strip()}". '
        if caption and caption.strip()
        else ""
    )

    return (
        "Use the provided restored family photograph as the exact first frame and visual anchor. "
        f"Create a short, photorealistic cinematic keepsake shot with {motion}. "
        f"{mood}"
        "Preserve the identities, age, facial features, clothing, background, lighting, era, and composition. "
        "Do not add text, subtitles, logos, new people, surreal motion, lip-sync, or large scene changes. "
        "Keep the movement tender, natural, and emotionally grounded, as if the moment has softly come back to life."
    ).strip()


async def polish_image_with_nanobanana(
    image_path: str,
    prompt: str,
) -> NanobananaEditResult:
    """Edit an image with Nano Banana using the configured model."""
    return await asyncio.to_thread(_polish_image_with_nanobanana_sync, image_path, prompt)


async def generate_video_with_veo(
    image_path: str,
    prompt: str,
) -> bytes:
    """Generate a video clip from a still image using Veo."""
    return await asyncio.to_thread(_generate_video_with_veo_sync, image_path, prompt)


@lru_cache()
def _get_client() -> genai.Client:
    if not settings.gemini_api_key.strip():
        raise GoogleMediaError("GEMINI_API_KEY is not configured")
    return genai.Client(api_key=settings.gemini_api_key)


def _polish_image_with_nanobanana_sync(
    image_path: str,
    prompt: str,
) -> NanobananaEditResult:
    client = _get_client()
    input_path = Path(image_path)
    if not input_path.exists():
        raise GoogleMediaError(f"Input image not found: {image_path}")

    with Image.open(input_path) as original:
        source_image = original.convert("RGB")
        response = client.models.generate_content(
            model=settings.nanobanana_image_model,
            contents=[source_image, prompt],
            config=types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]),
        )

    notes: list[str] = []
    output_image: Optional[Image.Image] = None
    for part in _response_parts(response):
        if getattr(part, "text", None):
            notes.append(str(part.text))
            continue
        if getattr(part, "inline_data", None) is not None and output_image is None:
            output_image = part.as_image().convert("RGB")

    if output_image is None:
        raise GoogleMediaError("Nano Banana returned no image output")

    logger.info(
        "Nano Banana image edit complete",
        input=image_path,
        model=settings.nanobanana_image_model,
    )
    return NanobananaEditResult(
        image=output_image,
        notes=notes,
        model=settings.nanobanana_image_model,
    )


def _generate_video_with_veo_sync(image_path: str, prompt: str) -> bytes:
    client = _get_client()
    input_path = Path(image_path)
    if not input_path.exists():
        raise GoogleMediaError(f"Input image not found: {image_path}")

    config = types.GenerateVideosConfig(
        aspect_ratio=settings.veo_video_aspect_ratio,
        resolution=settings.veo_video_resolution,
    )
    operation = client.models.generate_videos(
        model=settings.veo_video_model,
        prompt=prompt,
        image=types.Image.from_file(location=str(input_path)),
        config=config,
    )

    deadline = time.monotonic() + max(30, settings.veo_timeout_seconds)
    while not getattr(operation, "done", False):
        if time.monotonic() >= deadline:
            raise GoogleMediaError("Timed out while waiting for Veo video generation")
        time.sleep(max(2, settings.veo_poll_interval_seconds))
        operation = client.operations.get(operation)

    if getattr(operation, "error", None):
        raise GoogleMediaError(f"Veo video generation failed: {operation.error}")

    response = getattr(operation, "response", None)
    generated_videos = getattr(response, "generated_videos", None) or []
    if not generated_videos:
        raise GoogleMediaError("Veo returned no generated videos")

    generated_video = generated_videos[0]
    video_ref = getattr(generated_video, "video", None)
    if video_ref is None:
        raise GoogleMediaError("Veo response did not include a downloadable video file")

    downloaded = client.files.download(file=video_ref)
    if isinstance(downloaded, bytearray):
        downloaded = bytes(downloaded)
    if isinstance(downloaded, bytes):
        logger.info(
            "Veo video generation complete",
            input=image_path,
            model=settings.veo_video_model,
            size=len(downloaded),
        )
        return downloaded

    video_bytes = getattr(video_ref, "video_bytes", None)
    if isinstance(video_bytes, bytearray):
        video_bytes = bytes(video_bytes)
    if isinstance(video_bytes, bytes):
        return video_bytes

    raise GoogleMediaError("Veo download completed without video bytes")


def _response_parts(response: Any) -> list[Any]:
    """Extract response parts across SDK helper shapes."""
    parts = getattr(response, "parts", None)
    if parts:
        return list(parts)

    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        return []

    content = getattr(candidates[0], "content", None)
    return list(getattr(content, "parts", None) or [])
