"""Core image generation logic."""
from __future__ import annotations

import io
import os
import re
from dataclasses import dataclass
from pathlib import Path

from google import genai
from google.genai import types
from PIL import Image

MODEL_ID = "gemini-2.5-flash-image"

STYLE_PROMPTS = {
    "documentary": (
        "Documentary photograph in the style of German B2B trade press. "
        "Natural daylight or fluorescent shop lighting, no studio setup. "
        "Neutral white balance, no cinematic color grading. "
        "Subject focused, environment recognizable. "
        "No text overlays, no logos, no faces of identifiable real people. "
        "Aspect ratio 16:9, sharp focus."
    ),
    "cinematic": (
        "Cinematic photograph, shallow depth of field, golden hour lighting. "
        "Subtle teal-and-orange grade. Aspect ratio 16:9."
    ),
    "studio": (
        "Studio product photograph on seamless backdrop. "
        "Soft three-point lighting. Aspect ratio 16:9."
    ),
    "raw": "",
}


@dataclass
class GenerationConfig:
    style: str = "documentary"
    output_dir: Path = Path("output")
    width: int = 1568
    height: int = 880
    thumb_width: int = 400
    thumb_height: int = 225
    webp_quality: int = 85
    thumb_quality: int = 80


def slugify(text: str) -> str:
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[\s_]+", "-", text).strip("-")
    return text[:80] or "image"


def generate(prompt: str, name: str | None = None, cfg: GenerationConfig | None = None) -> dict:
    """Generate a hero image trio (png + webp + thumb).

    Returns dict with keys 'png', 'webp', 'thumb', 'name', 'prompt'.
    """
    cfg = cfg or GenerationConfig()
    if not name:
        name = slugify(prompt.split(",")[0])

    style_prefix = STYLE_PROMPTS.get(cfg.style, STYLE_PROMPTS["documentary"])
    full_prompt = f"{style_prefix}\n\n{prompt}".strip()

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment.")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=full_prompt,
        config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
    )

    image_bytes = None
    for part in response.candidates[0].content.parts:
        if part.inline_data:
            image_bytes = part.inline_data.data
            break
    if not image_bytes:
        raise RuntimeError("No image in response. Gemini may have refused the prompt.")

    img = Image.open(io.BytesIO(image_bytes))
    if img.size != (cfg.width, cfg.height):
        img = img.resize((cfg.width, cfg.height), Image.LANCZOS)

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    png_path = cfg.output_dir / f"{name}.png"
    webp_path = cfg.output_dir / f"{name}.webp"
    thumb_path = cfg.output_dir / f"{name}-{cfg.thumb_width}.webp"

    img.save(png_path, "PNG", optimize=True)
    img.save(webp_path, "WEBP", quality=cfg.webp_quality, method=6)
    thumb = img.resize((cfg.thumb_width, cfg.thumb_height), Image.LANCZOS)
    thumb.save(thumb_path, "WEBP", quality=cfg.thumb_quality, method=6)

    return {"name": name, "prompt": prompt, "png": str(png_path), "webp": str(webp_path), "thumb": str(thumb_path)}
