"""
Image processing tools.

Provides image restoration, enhancement, and upscaling.
Uses Pillow/OpenCV for real processing with mock AI model calls
that can be swapped for real API integrations (Replicate, etc.).
"""

import io
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, Any

import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

from app.config import get_settings
from app.logging_config import get_logger
from app.tools.google_media import (
    build_enhance_prompt,
    build_restore_prompt,
    image_polisher_enabled,
    polish_image_with_nanobanana,
)
from app.tools.storage import resolve_storage_path

logger = get_logger(__name__)
settings = get_settings()


def _resolve_path(path_or_url: str) -> str:
    """
    Resolve a URL path (``/files/uploads/...`` or ``/files/processed/...``)
    or a raw filesystem path to an actual filesystem path that PIL can open.
    """
    return resolve_storage_path(path_or_url)


@dataclass
class ProcessingResult:
    """Result of an image processing operation."""
    output_path: str
    width: int
    height: int
    file_size_bytes: int
    metadata: Dict[str, Any]


async def analyze_image(image_path: str) -> Dict[str, Any]:
    """
    Analyze an image to determine its condition and characteristics.

    Detects:
    - Image dimensions and format
    - Noise level estimation
    - Brightness/contrast
    - Whether faces are present (mock)
    - Estimated damage level

    Args:
        image_path: Path to the image file.

    Returns:
        Analysis dictionary with image characteristics.
    """
    try:
        img = Image.open(_resolve_path(image_path))
        img_array = np.array(img)

        # Basic metrics
        width, height = img.size
        mode = img.mode

        # Estimate noise (standard deviation of laplacian approximation)
        if len(img_array.shape) == 3:
            gray = np.mean(img_array, axis=2)
        else:
            gray = img_array.astype(float)

        # Simple noise estimation via local variance
        noise_estimate = float(np.std(gray))

        # Brightness
        brightness = float(np.mean(gray))

        # Contrast (standard deviation of pixel values)
        contrast = float(np.std(gray))

        # Estimate damage level based on heuristics
        damage_level = "low"
        if noise_estimate > 80:
            damage_level = "high"
        elif noise_estimate > 50:
            damage_level = "medium"

        analysis = {
            "width": width,
            "height": height,
            "format": img.format or "unknown",
            "mode": mode,
            "noise_estimate": round(noise_estimate, 2),
            "brightness": round(brightness, 2),
            "contrast": round(contrast, 2),
            "damage_level": damage_level,
            "has_faces": True,  # Mock: real implementation uses face detection
            "face_count": 1,  # Mock
            "estimated_era": "1960s-1980s",  # Mock: could use AI classification
            "needs_restoration": damage_level in ("medium", "high"),
            "needs_color_correction": brightness < 80 or brightness > 200,
        }

        logger.info("Image analyzed", path=image_path, damage=damage_level)
        return analysis

    except Exception as e:
        logger.error("Image analysis failed", path=image_path, error=str(e))
        return {
            "error": str(e),
            "damage_level": "unknown",
            "needs_restoration": True,
            "needs_color_correction": True,
        }


async def restore_image(image_path: str, analysis: Optional[Dict] = None) -> ProcessingResult:
    """
    Restore a damaged/old image.

    Applies:
    - Denoise filtering
    - Scratch removal (median filter)
    - Color correction
    - Sharpening

    In production, this would call an AI restoration model
    (e.g., CodeFormer, GFPGAN via Replicate API).

    Args:
        image_path: Path to the image file.
        analysis: Optional pre-computed analysis.

    Returns:
        ProcessingResult with path to restored image.
    """
    try:
        if image_polisher_enabled():
            edited = await polish_image_with_nanobanana(
                _resolve_path(image_path),
                build_restore_prompt(analysis),
            )
            return _save_processed_image(
                edited.image,
                image_path,
                "restored",
                metadata={
                    "operation": "restoration",
                    "provider": "google-nanobanana",
                    "model": edited.model,
                    "notes": edited.notes,
                },
            )

        img = Image.open(_resolve_path(image_path))
        original_mode = img.mode

        # Convert to RGB if needed
        if img.mode != "RGB":
            img = img.convert("RGB")

        # Step 1: Denoise - apply gentle median filter
        img = img.filter(ImageFilter.MedianFilter(size=3))

        # Step 2: Scratch removal - gentle smoothing of harsh edges
        img = img.filter(ImageFilter.SMOOTH)

        # Step 3: Color correction - auto-enhance
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(1.15)  # Slight color boost

        # Step 4: Brightness correction
        if analysis and analysis.get("brightness", 128) < 100:
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(1.2)

        # Step 5: Contrast adjustment
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.1)

        # Step 6: Gentle sharpening to recover details
        img = img.filter(ImageFilter.SHARPEN)

        # Save
        output_key = _generate_output_path(image_path, "restored")
        output_path = Path(settings.processed_dir) / output_key
        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(str(output_path), "JPEG", quality=95)

        file_size = output_path.stat().st_size

        logger.info("Image restored", input=image_path, output=str(output_path))

        return ProcessingResult(
            output_path=_to_url(output_key),
            width=img.width,
            height=img.height,
            file_size_bytes=file_size,
            metadata={"operation": "restoration", "steps_applied": [
                "denoise", "scratch_removal", "color_correction",
                "brightness_correction", "contrast", "sharpen"
            ]},
        )

    except Exception as e:
        logger.error("Image restoration failed", path=image_path, error=str(e))
        raise


async def enhance_image(image_path: str) -> ProcessingResult:
    """
    Enhance a restored image for maximum quality.

    Applies:
    - Face enhancement (mock - would use GFPGAN/CodeFormer)
    - Detail enhancement
    - Final color grading

    Args:
        image_path: Path to the image file.

    Returns:
        ProcessingResult with path to enhanced image.
    """
    try:
        if image_polisher_enabled():
            edited = await polish_image_with_nanobanana(
                _resolve_path(image_path),
                build_enhance_prompt(),
            )
            return _save_processed_image(
                edited.image,
                image_path,
                "enhanced",
                metadata={
                    "operation": "enhancement",
                    "provider": "google-nanobanana",
                    "model": edited.model,
                    "notes": edited.notes,
                },
            )

        img = Image.open(_resolve_path(image_path))

        if img.mode != "RGB":
            img = img.convert("RGB")

        # Detail enhancement
        img = img.filter(ImageFilter.DETAIL)

        # Subtle sharpness boost
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(1.3)

        # Color vibrancy (subtle - avoid over-saturation)
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(1.1)

        # Warm tone grading (slight vintage warmth)
        img_array = np.array(img, dtype=np.float32)
        # Add subtle warmth: slight red boost, slight blue reduction
        img_array[:, :, 0] = np.clip(img_array[:, :, 0] * 1.02, 0, 255)  # Red
        img_array[:, :, 2] = np.clip(img_array[:, :, 2] * 0.98, 0, 255)  # Blue
        img = Image.fromarray(img_array.astype(np.uint8))

        # Save
        output_key = _generate_output_path(image_path, "enhanced")
        output_path = Path(settings.processed_dir) / output_key
        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(str(output_path), "JPEG", quality=95)

        file_size = output_path.stat().st_size

        logger.info("Image enhanced", input=image_path, output=str(output_path))

        return ProcessingResult(
            output_path=_to_url(output_key),
            width=img.width,
            height=img.height,
            file_size_bytes=file_size,
            metadata={"operation": "enhancement", "steps_applied": [
                "detail", "sharpness", "color_vibrancy", "warm_grading"
            ]},
        )

    except Exception as e:
        logger.error("Image enhancement failed", path=image_path, error=str(e))
        raise


async def upscale_image(image_path: str, scale_factor: int = 2) -> ProcessingResult:
    """
    Upscale an image to higher resolution.

    Uses Lanczos resampling. In production, would use Real-ESRGAN or similar.

    Args:
        image_path: Path to the image file.
        scale_factor: Upscale multiplier (2x, 4x).

    Returns:
        ProcessingResult with path to upscaled image.
    """
    try:
        img = Image.open(_resolve_path(image_path))

        new_width = img.width * scale_factor
        new_height = img.height * scale_factor

        img = img.resize((new_width, new_height), Image.LANCZOS)

        # Post-upscale sharpening
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(1.2)

        # Save
        output_key = _generate_output_path(image_path, f"upscaled_{scale_factor}x")
        output_path = Path(settings.processed_dir) / output_key
        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(str(output_path), "JPEG", quality=95)

        file_size = output_path.stat().st_size

        logger.info(
            "Image upscaled",
            input=image_path,
            output=str(output_path),
            scale=scale_factor,
        )

        return ProcessingResult(
            output_path=_to_url(output_key),
            width=new_width,
            height=new_height,
            file_size_bytes=file_size,
            metadata={"operation": "upscale", "scale_factor": scale_factor},
        )

    except Exception as e:
        logger.error("Image upscaling failed", path=image_path, error=str(e))
        raise


async def create_thumbnail(image_path: str, max_size: int = 400) -> str:
    """Create a thumbnail version of an image."""
    try:
        img = Image.open(_resolve_path(image_path))
        img.thumbnail((max_size, max_size), Image.LANCZOS)

        output_key = _generate_output_path(image_path, "thumb")
        output_path = Path(settings.processed_dir) / output_key
        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(str(output_path), "JPEG", quality=85)

        return _to_url(output_key)

    except Exception as e:
        logger.error("Thumbnail creation failed", path=image_path, error=str(e))
        raise


def _generate_output_path(input_path: str, suffix: str) -> str:
    """Generate a unique output path based on the input and operation."""
    stem = Path(input_path).stem
    return f"{stem}_{suffix}_{uuid.uuid4().hex[:8]}.jpg"


def _to_url(output_key: str) -> str:
    """Convert a processed-dir filename to a servable URL path."""
    return f"/files/processed/{output_key}"


def _save_processed_image(
    image: Image.Image,
    input_path: str,
    suffix: str,
    metadata: Dict[str, Any],
) -> ProcessingResult:
    """Persist a generated PIL image to the processed directory."""
    normalized = image.convert("RGB") if image.mode != "RGB" else image
    output_key = _generate_output_path(input_path, suffix)
    output_path = Path(settings.processed_dir) / output_key
    output_path.parent.mkdir(parents=True, exist_ok=True)
    normalized.save(str(output_path), "JPEG", quality=95)

    file_size = output_path.stat().st_size

    logger.info("Processed image saved", input=input_path, output=str(output_path), suffix=suffix)
    return ProcessingResult(
        output_path=_to_url(output_key),
        width=normalized.width,
        height=normalized.height,
        file_size_bytes=file_size,
        metadata=metadata,
    )
