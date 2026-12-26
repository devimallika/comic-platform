"""Image generation service: Cloudflare Workers AI (FLUX.1-schnell) + AI Horde + Demo artwork."""
from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import logging
import math
import textwrap
from typing import List, Optional, Tuple

import httpx
from PIL import Image, ImageDraw, ImageFont

from config import settings

logger = logging.getLogger(__name__)

STYLE_SUFFIXES = {
    "cartoon": "cartoon comic book art, bold clean outlines, expressive characters, vibrant flat colors, cel shading",
    "anime": "anime manga comic panel art, crisp linework, dramatic lighting, cel shaded, vibrant colors",
    "graphic-novel": "graphic novel comic book illustration, cinematic composition, inked linework, dramatic shadows, rich color palette",
}


def build_panel_prompt(description: str, character_descriptions: List[str], style: str) -> str:
    style_suffix = STYLE_SUFFIXES.get(style, STYLE_SUFFIXES["graphic-novel"])
    parts = [description.strip()]
    if character_descriptions:
        parts.append("characters: " + "; ".join(c.strip() for c in character_descriptions if c.strip()))
    parts.append(f"{style_suffix}, high detail, no speech bubbles, no text")
    return ", ".join(parts)


def build_character_ref_prompt(visual_description: str, style: str) -> str:
    style_suffix = STYLE_SUFFIXES.get(style, STYLE_SUFFIXES["graphic-novel"])
    return (
        f"{visual_description}, character reference turnaround sheet, front view, side view, back view, "
        f"full body, clean white background, neutral pose, {style_suffix}"
    )


def build_cover_prompt(main_char_desc: str, genre: str, style: str, title: str) -> str:
    style_suffix = STYLE_SUFFIXES.get(style, STYLE_SUFFIXES["graphic-novel"])
    char_part = f"{main_char_desc}, " if main_char_desc else ""
    return (
        f"{char_part}{genre} comic book cover illustration, dramatic heroic pose, "
        f"open negative space at top for title, cinematic lighting, {style_suffix}, masterpiece"
    )


async def _generate_cloudflare(prompt: str, width: int = 1024, height: int = 1024) -> Optional[bytes]:
    if not settings.has_cloudflare:
        return None

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{settings.CF_ACCOUNT_ID}/ai/run/{settings.CF_MODEL}"
    )
    headers = {
        "Authorization": f"Bearer {settings.CF_API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {"prompt": prompt, "num_steps": 6}

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, headers=headers, json=payload)

        if resp.status_code != 200:
            logger.warning("Cloudflare AI error %s: %s", resp.status_code, resp.text[:300])
            return None

        ct = resp.headers.get("content-type", "")
        if "image/" in ct:
            return resp.content

        data = resp.json()
        img_b64 = (data.get("result") or {}).get("image")
        if img_b64:
            return base64.b64decode(img_b64)
        logger.warning("Cloudflare response did not contain image bytes: %s", str(data)[:200])
        return None
    except Exception as exc:
        logger.warning("Cloudflare AI exception: %s", exc)
        return None


async def _generate_ai_horde(
    prompt: str, width: int = 1024, height: int = 1024
) -> Optional[bytes]:
    """Queue-based free SDXL generation on AI Horde with polling."""
    headers = {
        "apikey": settings.AI_HORDE_API_KEY or "0000000000",
        "Content-Type": "application/json",
        "Client-Agent": "ComicForge:1.0:github",
    }
    payload = {
        "prompt": prompt,
        "params": {
            "width": width,
            "height": height,
            "cfg_scale": 7,
            "sampler_name": "k_euler_a",
            "steps": 20,
            "n": 1,
        },
        "models": ["SDXL 1.0"],
        "r2": True,
        "trusted_workers": True,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            submit = await client.post(
                "https://aihorde.net/api/v2/generate/async", headers=headers, json=payload
            )
            if submit.status_code not in (200, 202):
                logger.warning("AI Horde submit failed (%s): %s", submit.status_code, submit.text[:200])
                return None

            job_id = submit.json().get("id")
            if not job_id:
                return None

            deadline = asyncio.get_event_loop().time() + settings.AI_HORDE_TIMEOUT_SECONDS
            while asyncio.get_event_loop().time() < deadline:
                await asyncio.sleep(5)
                check = await client.get(
                    f"https://aihorde.net/api/v2/generate/check/{job_id}", headers=headers
                )
                if check.status_code != 200:
                    continue
                status_data = check.json()
                if status_data.get("done"):
                    result = await client.get(
                        f"https://aihorde.net/api/v2/generate/status/{job_id}", headers=headers
                    )
                    if result.status_code == 200:
                        gens = result.json().get("generations") or []
                        if gens and gens[0].get("img"):
                            img_ref = gens[0]["img"]
                            if img_ref.startswith("http"):
                                img_resp = await client.get(img_ref)
                                if img_resp.status_code == 200:
                                    return img_resp.content
                            else:
                                return base64.b64decode(img_ref)
                    return None
                if status_data.get("faulted"):
                    return None
        logger.warning("AI Horde job %s timed out.", job_id)
        return None
    except Exception as exc:
        logger.warning("AI Horde exception: %s", exc)
        return None


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/comicbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate_placeholder_comic_art(
    prompt: str,
    width: int = 1024,
    height: int = 1024,
    label: str = "PANEL PREVIEW",
    style: str = "graphic-novel",
) -> bytes:
    """
    Generate a stylish comic-book placeholder illustration with halftone dots,
    sunburst speed lines, color gradient, and prompt caption (used when API keys
    are absent or external providers are unavailable).
    """
    digest = hashlib.md5(prompt.encode("utf-8")).digest()
    palettes = [
        ((24, 34, 68), (224, 79, 95), (249, 200, 70)),
        ((20, 56, 74), (42, 157, 143), (233, 196, 106)),
        ((52, 24, 66), (155, 81, 224), (242, 153, 74)),
        ((29, 45, 68), (62, 92, 118), (240, 235, 216)),
        ((72, 20, 32), (214, 40, 40), (252, 191, 73)),
    ]
    c1, c2, accent = palettes[digest[0] % len(palettes)]

    img = Image.new("RGB", (width, height), c1)
    draw = ImageDraw.Draw(img)

    # Vertical gradient sky
    for y in range(height):
        t = y / max(height - 1, 1)
        r = int(c1[0] * (1 - t) + c2[0] * t)
        g = int(c1[1] * (1 - t) + c2[1] * t)
        b = int(c1[2] * (1 - t) + c2[2] * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Comic speed lines radiating from offset focal point
    cx = int(width * (0.35 + (digest[1] % 30) / 100.0))
    cy = int(height * (0.32 + (digest[2] % 25) / 100.0))
    ray_count = 28
    max_r = int(math.hypot(width, height))
    for i in range(ray_count):
        if i % 2 == 0:
            a1 = (2 * math.pi * i) / ray_count
            a2 = a1 + (math.pi / ray_count) * 0.55
            p1 = (cx, cy)
            p2 = (cx + int(math.cos(a1) * max_r), cy + int(math.sin(a1) * max_r))
            p3 = (cx + int(math.cos(a2) * max_r), cy + int(math.sin(a2) * max_r))
            draw.polygon([p1, p2, p3], fill=accent if i % 4 == 0 else (255, 255, 255))

    # Subtle dark wash so art looks atmospheric
    overlay = Image.new("RGBA", (width, height), (c1[0], c1[1], c1[2], 175))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(img)

    # Halftone dot grid along lower band
    dot_step = 28
    for y in range(int(height * 0.55), height, dot_step):
        radius = max(2, int(((y - height * 0.55) / (height * 0.45)) * 7))
        for x in range(14, width, dot_step):
            draw.ellipse(
                [x - radius, y - radius, x + radius, y + radius],
                fill=(accent[0], accent[1], accent[2], 95),
            )

    # Stylized silhouette horizon / hero circle
    orb_r = int(min(width, height) * 0.22)
    draw.ellipse([cx - orb_r, cy - orb_r, cx + orb_r, cy + orb_r], fill=accent, outline=(18, 18, 18), width=5)

    # Comic border frame
    draw.rectangle([12, 12, width - 12, height - 12], outline=(18, 18, 18), width=8)

    # Badge at top-left
    badge_font = _get_font(max(18, width // 36))
    badge_text = f"{label}  •  {style.upper()}"
    bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.rounded_rectangle([28, 28, 28 + bw + 32, 28 + bh + 18], radius=8, fill=accent, outline=(18, 18, 18), width=3)
    draw.text((44, 35), badge_text, fill=(18, 18, 18), font=badge_font)

    # Wrapped prompt preview near bottom
    prompt_font = _get_font(max(16, width // 40))
    short_prompt = prompt[:160] + ("..." if len(prompt) > 160 else "")
    lines = textwrap.wrap(short_prompt, width=42)[:4]
    if lines:
        line_h = max(24, width // 30)
        box_h = len(lines) * line_h + 32
        box_y = height - box_h - 32
        draw.rounded_rectangle(
            [32, box_y, width - 32, box_y + box_h],
            radius=12,
            fill=(15, 20, 34, 220),
            outline=accent,
            width=3,
        )
        for idx, line in enumerate(lines):
            draw.text((52, box_y + 16 + idx * line_h), line, fill=(245, 245, 245), font=prompt_font)

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()


async def generate_image(
    prompt: str,
    width: int = 1024,
    height: int = 1024,
    prefer_ai_horde: bool = False,
    label: str = "DEMO ART",
    style: str = "graphic-novel",
) -> Tuple[bytes, str]:
    """
    Generate an image using Cloudflare Workers AI -> AI Horde -> placeholder art.
    Returns (png_bytes, provider_name).
    """
    if not prefer_ai_horde and settings.has_cloudflare:
        img = await _generate_cloudflare(prompt, width=width, height=height)
        if img:
            return img, "cloudflare"

    if settings.has_cloudflare or settings.AI_HORDE_API_KEY:
        # Only attempt external AI Horde when explicitly preferred or CF quota exhausted
        if prefer_ai_horde:
            img = await _generate_ai_horde(prompt, width=width, height=height)
            if img:
                return img, "ai_horde"

    img = generate_placeholder_comic_art(
        prompt, width=width, height=height, label=label, style=style
    )
    return img, "demo"
