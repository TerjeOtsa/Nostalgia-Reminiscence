"""
Video generation tool.

Creates cinematic keepsake videos from restored images using subtle motion,
gentle title cards, and caption overlays.
"""

import textwrap
import uuid
from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from app.config import get_settings
from app.logging_config import get_logger
from app.tools.google_media import (
    build_veo_prompt,
    generate_video_with_veo,
    video_provider_enabled,
)
from app.tools.storage import resolve_storage_path

logger = get_logger(__name__)
settings = get_settings()

VIDEO_FPS = 30
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
SECONDS_PER_IMAGE = 5
TRANSITION_SECONDS = 1
TITLE_CARD_SECONDS = 2

_SERIF_FONTS = [
    "C:/Windows/Fonts/georgia.ttf",
    "C:/Windows/Fonts/times.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
]
_SANS_FONTS = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _resolve_path(path_or_url: str) -> str:
    """Resolve a URL-like file path to the backend filesystem."""
    return resolve_storage_path(path_or_url)


def _to_url(output_key: str) -> str:
    """Convert a processed-dir filename to a servable URL path."""
    return f"/files/processed/{output_key}"


async def animate_image(
    image_path: str,
    effect: str = "ken_burns",
    duration_seconds: int = SECONDS_PER_IMAGE,
    caption: Optional[str] = None,
) -> str:
    """Create a short animated clip from a single image."""
    try:
        if video_provider_enabled():
            raw_name = f"clip_raw_{uuid.uuid4().hex[:8]}.mp4"
            raw_path = Path(settings.processed_dir) / raw_name
            output_name = f"clip_{uuid.uuid4().hex[:8]}.mp4"
            output_path = Path(settings.processed_dir) / output_name
            output_path.parent.mkdir(parents=True, exist_ok=True)

            veo_bytes = await generate_video_with_veo(
                _resolve_path(image_path),
                build_veo_prompt(caption=caption, effect=effect),
            )
            raw_path.write_bytes(veo_bytes)

            try:
                _rewrite_video_clip(raw_path, output_path, caption=caption)
            except Exception:
                if output_path.exists():
                    output_path.unlink()
                raw_path.replace(output_path)
            finally:
                if raw_path.exists():
                    raw_path.unlink(missing_ok=True)

            logger.info("Image animated with Veo", input=image_path, output=str(output_path))
            return _to_url(output_name)

        canvas = _load_cinematic_canvas(_resolve_path(image_path))
        total_frames = max(1, duration_seconds * VIDEO_FPS)
        output_name = f"clip_{uuid.uuid4().hex[:8]}.mp4"
        output_path = Path(settings.processed_dir) / output_name
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(
            str(output_path), fourcc, VIDEO_FPS, (VIDEO_WIDTH, VIDEO_HEIGHT)
        )

        for frame_idx in range(total_frames):
            t = frame_idx / max(1, total_frames - 1)
            frame = _apply_motion_effect(canvas, effect, t)
            if caption:
                frame = _draw_caption_overlay(frame, caption, t)
            writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

        writer.release()
        logger.info("Image animated", input=image_path, effect=effect, output=str(output_path))
        return _to_url(output_name)

    except Exception as e:
        logger.error("Image animation failed", path=image_path, error=str(e))
        raise


async def generate_video(
    image_paths: List[str],
    title: Optional[str] = None,
    captions: Optional[List[Optional[str]]] = None,
    effects: Optional[List[str]] = None,
    subtitle: Optional[str] = None,
    clip_paths: Optional[List[str]] = None,
) -> str:
    """Generate a cinematic video from one or more images."""
    if not image_paths:
        raise ValueError("At least one image is required")

    try:
        if video_provider_enabled() and clip_paths:
            return _compile_video_from_clips(
                clip_paths=clip_paths,
                title=title,
                subtitle=subtitle,
            )

        available_effects = ["ken_burns", "zoom_in", "pan_left"]
        if effects is None:
            effects = [available_effects[i % len(available_effects)] for i in range(len(image_paths))]
        if captions is None:
            captions = [None] * len(image_paths)

        images = [_load_cinematic_canvas(_resolve_path(path)) for path in image_paths]
        frames_per_image = SECONDS_PER_IMAGE * VIDEO_FPS
        transition_frames = TRANSITION_SECONDS * VIDEO_FPS

        output_name = f"video_{uuid.uuid4().hex[:8]}.mp4"
        output_path = Path(settings.processed_dir) / output_name
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(
            str(output_path), fourcc, VIDEO_FPS, (VIDEO_WIDTH, VIDEO_HEIGHT)
        )

        if title:
            for frame in _build_title_card_frames(
                title=title,
                subtitle=subtitle or "A keepsake film from lovingly restored memories",
            ):
                writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

        for img_idx, (img_array, effect) in enumerate(zip(images, effects)):
            caption = captions[img_idx] if img_idx < len(captions) else None
            for frame_idx in range(frames_per_image):
                t = frame_idx / max(1, frames_per_image - 1)
                frame = _apply_motion_effect(img_array, effect, t)

                if img_idx < len(images) - 1 and frame_idx >= frames_per_image - transition_frames:
                    next_img = _apply_motion_effect(
                        images[img_idx + 1],
                        effects[(img_idx + 1) % len(effects)],
                        0.05,
                    )
                    blend_t = (frame_idx - (frames_per_image - transition_frames)) / max(1, transition_frames)
                    frame = _cross_fade(frame, next_img, blend_t)

                if caption:
                    frame = _draw_caption_overlay(frame, caption, t)

                writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

        writer.release()
        logger.info("Video generated", image_count=len(image_paths), output=str(output_path))
        return _to_url(output_name)

    except Exception as e:
        logger.error("Video generation failed", error=str(e))
        raise


def _load_cinematic_canvas(image_path: str) -> np.ndarray:
    """Prepare an image on a cinematic 16:9 canvas without stretching it."""
    img = Image.open(image_path).convert("RGB")

    background = ImageOps.fit(img, (VIDEO_WIDTH, VIDEO_HEIGHT), method=Image.LANCZOS)
    background = background.filter(ImageFilter.GaussianBlur(radius=24))
    background = ImageEnhance.Brightness(background).enhance(0.72)
    background = ImageEnhance.Color(background).enhance(0.88)
    canvas = background.convert("RGBA")

    framed = img.copy()
    framed.thumbnail((int(VIDEO_WIDTH * 0.82), int(VIDEO_HEIGHT * 0.78)), Image.LANCZOS)
    x = (VIDEO_WIDTH - framed.width) // 2
    y = (VIDEO_HEIGHT - framed.height) // 2

    shadow = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle(
        [x - 14, y - 14, x + framed.width + 14, y + framed.height + 14],
        radius=34,
        fill=(28, 20, 14, 115),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=26))
    canvas.alpha_composite(shadow)

    matte = Image.new("RGBA", (framed.width + 20, framed.height + 20), (247, 242, 233, 245))
    matte_draw = ImageDraw.Draw(matte)
    matte_draw.rounded_rectangle(
        [0, 0, matte.width - 1, matte.height - 1],
        radius=28,
        outline=(214, 196, 170, 255),
        width=2,
    )
    canvas.alpha_composite(matte, (x - 10, y - 10))
    canvas.alpha_composite(framed.convert("RGBA"), (x, y))

    vignette = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    vignette_draw = ImageDraw.Draw(vignette)
    vignette_draw.rectangle([0, 0, VIDEO_WIDTH, VIDEO_HEIGHT], fill=(32, 20, 14, 38))
    vignette = vignette.filter(ImageFilter.GaussianBlur(radius=80))
    canvas.alpha_composite(vignette)

    return np.array(canvas.convert("RGB"))


def _compile_video_from_clips(
    clip_paths: List[str],
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
) -> str:
    """Compile pre-generated clips into one keepsake film."""
    output_name = f"video_{uuid.uuid4().hex[:8]}.mp4"
    output_path = Path(settings.processed_dir) / output_name
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(
        str(output_path), fourcc, VIDEO_FPS, (VIDEO_WIDTH, VIDEO_HEIGHT)
    )

    try:
        if title:
            for frame in _build_title_card_frames(
                title=title,
                subtitle=subtitle or "A keepsake film from lovingly restored memories",
            ):
                writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))

        for clip_path in clip_paths:
            _append_clip_to_writer(writer, _resolve_path(clip_path))
    finally:
        writer.release()

    logger.info("Compiled cinematic video from clips", clips=len(clip_paths), output=str(output_path))
    return _to_url(output_name)


def _rewrite_video_clip(input_path: Path, output_path: Path, caption: Optional[str] = None) -> None:
    """Normalize a generated video clip and optionally add the keepsake caption overlay."""
    capture = cv2.VideoCapture(str(input_path))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open clip for rewriting: {input_path}")

    fps = capture.get(cv2.CAP_PROP_FPS) or VIDEO_FPS
    if fps <= 0:
        fps = VIDEO_FPS
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(output_path), fourcc, fps, (VIDEO_WIDTH, VIDEO_HEIGHT))

    try:
        frame_index = 0
        while True:
            ok, frame = capture.read()
            if not ok:
                break

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            if frame_rgb.shape[1] != VIDEO_WIDTH or frame_rgb.shape[0] != VIDEO_HEIGHT:
                frame_rgb = cv2.resize(
                    frame_rgb,
                    (VIDEO_WIDTH, VIDEO_HEIGHT),
                    interpolation=cv2.INTER_LANCZOS4,
                )

            if caption:
                denominator = max(1, total_frames - 1)
                progress = frame_index / denominator
                frame_rgb = _draw_caption_overlay(frame_rgb, caption, progress)

            writer.write(cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR))
            frame_index += 1
    finally:
        capture.release()
        writer.release()


def _append_clip_to_writer(writer: cv2.VideoWriter, clip_path: str) -> None:
    """Append every frame from a clip onto an open writer."""
    capture = cv2.VideoCapture(str(clip_path))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open clip: {clip_path}")

    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break

            if frame.shape[1] != VIDEO_WIDTH or frame.shape[0] != VIDEO_HEIGHT:
                frame = cv2.resize(frame, (VIDEO_WIDTH, VIDEO_HEIGHT), interpolation=cv2.INTER_LANCZOS4)
            writer.write(frame)
    finally:
        capture.release()


def _build_title_card_frames(title: str, subtitle: str) -> list[np.ndarray]:
    """Create a short warm title card sequence."""
    frames: list[np.ndarray] = []
    total_frames = TITLE_CARD_SECONDS * VIDEO_FPS

    for frame_idx in range(total_frames):
        t = frame_idx / max(1, total_frames - 1)
        base = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), "#2f2017")
        glow = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow)
        offset = int(60 * t)
        glow_draw.ellipse(
            [320 - offset, 180 - offset, 1500 + offset, 960 + offset],
            fill=(214, 170, 112, 78),
        )
        glow = glow.filter(ImageFilter.GaussianBlur(radius=110))
        base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGBA")

        draw = ImageDraw.Draw(base)
        title_font = _get_font(74, serif=True)
        subtitle_font = _get_font(30, serif=False)

        title_box = draw.multiline_textbbox((0, 0), title, font=title_font, align="center")
        subtitle_box = draw.multiline_textbbox((0, 0), subtitle, font=subtitle_font, align="center")
        title_width = title_box[2] - title_box[0]
        subtitle_width = subtitle_box[2] - subtitle_box[0]

        alpha = _fade_alpha(t)
        draw.rounded_rectangle(
            [
                (VIDEO_WIDTH - max(title_width, subtitle_width) - 180) / 2,
                320,
                (VIDEO_WIDTH + max(title_width, subtitle_width) + 180) / 2,
                760,
            ],
            radius=38,
            fill=(20, 12, 9, int(165 * alpha)),
            outline=(212, 183, 146, int(110 * alpha)),
            width=2,
        )
        draw.text(
            ((VIDEO_WIDTH - title_width) / 2, 420),
            title,
            font=title_font,
            fill=(247, 241, 232, int(255 * alpha)),
        )
        draw.text(
            ((VIDEO_WIDTH - subtitle_width) / 2, 550),
            subtitle,
            font=subtitle_font,
            fill=(230, 213, 194, int(220 * alpha)),
        )

        frames.append(np.array(base.convert("RGB")))

    return frames


def _apply_motion_effect(img: np.ndarray, effect: str, t: float) -> np.ndarray:
    """Apply a subtle cinematic motion effect to a frame."""
    if effect == "zoom_in":
        return _apply_zoom(img, t, zoom_start=1.0, zoom_end=1.12)
    if effect == "pan_left":
        return _apply_pan(img, t, direction="left")
    return _apply_ken_burns(img, t)


def _apply_ken_burns(img: np.ndarray, t: float) -> np.ndarray:
    """Apply a gentle zoom and pan."""
    h, w = img.shape[:2]
    zoom = 1.0 + t * 0.08
    cx = int(w * (0.5 + t * 0.015))
    cy = int(h * (0.5 + t * 0.01))
    return _crop_and_resize(img, cx, cy, zoom, w, h)


def _apply_zoom(img: np.ndarray, t: float, zoom_start: float, zoom_end: float) -> np.ndarray:
    """Apply gradual zoom effect."""
    h, w = img.shape[:2]
    zoom = zoom_start + t * (zoom_end - zoom_start)
    return _crop_and_resize(img, w // 2, h // 2, zoom, w, h)


def _apply_pan(img: np.ndarray, t: float, direction: str) -> np.ndarray:
    """Apply a slow horizontal pan."""
    h, w = img.shape[:2]
    zoom = 1.12

    if direction == "left":
        cx = int(w * (0.54 - t * 0.08))
    else:
        cx = int(w * (0.46 + t * 0.08))
    return _crop_and_resize(img, cx, h // 2, zoom, w, h)


def _crop_and_resize(
    img: np.ndarray, cx: int, cy: int, zoom: float, target_w: int, target_h: int
) -> np.ndarray:
    """Crop around a center point with zoom and resize back to target size."""
    h, w = img.shape[:2]
    crop_w = max(1, int(w / zoom))
    crop_h = max(1, int(h / zoom))

    x1 = max(0, cx - crop_w // 2)
    y1 = max(0, cy - crop_h // 2)
    x2 = min(w, x1 + crop_w)
    y2 = min(h, y1 + crop_h)

    if x2 - x1 < crop_w:
        x1 = max(0, x2 - crop_w)
    if y2 - y1 < crop_h:
        y1 = max(0, y2 - crop_h)

    cropped = img[y1:y2, x1:x2]
    return cv2.resize(cropped, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)


def _cross_fade(img1: np.ndarray, img2: np.ndarray, t: float) -> np.ndarray:
    """Cross-fade between two frames."""
    t = np.clip(t, 0.0, 1.0)
    return (img1.astype(float) * (1 - t) + img2.astype(float) * t).astype(np.uint8)


def _draw_caption_overlay(frame: np.ndarray, caption: str, progress: float) -> np.ndarray:
    """Draw a soft caption card near the bottom of a frame."""
    alpha = _fade_alpha(progress)
    if alpha <= 0:
        return frame

    image = Image.fromarray(frame).convert("RGBA")
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    text = "\n".join(textwrap.wrap(caption.strip(), width=34))
    font = _get_font(30, serif=True)
    text_box = draw.multiline_textbbox((0, 0), text, font=font, spacing=8, align="center")
    text_width = text_box[2] - text_box[0]
    text_height = text_box[3] - text_box[1]

    box_width = text_width + 120
    box_height = text_height + 70
    x1 = (VIDEO_WIDTH - box_width) / 2
    y1 = VIDEO_HEIGHT - box_height - 72
    x2 = x1 + box_width
    y2 = y1 + box_height

    draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=28,
        fill=(20, 12, 9, int(170 * alpha)),
        outline=(215, 193, 165, int(90 * alpha)),
        width=2,
    )
    draw.multiline_text(
        ((VIDEO_WIDTH - text_width) / 2, y1 + 34),
        text,
        font=font,
        fill=(247, 241, 232, int(255 * alpha)),
        spacing=8,
        align="center",
    )

    return np.array(Image.alpha_composite(image, overlay).convert("RGB"))


def _fade_alpha(progress: float) -> float:
    """Fade text in and out softly across the duration of a clip."""
    fade_in = min(1.0, max(0.0, progress / 0.18))
    fade_out = min(1.0, max(0.0, (1.0 - progress) / 0.2))
    return min(fade_in, fade_out)


def _get_font(size: int, serif: bool) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a pleasant system font with graceful fallbacks."""
    candidates = _SERIF_FONTS if serif else _SANS_FONTS
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()
