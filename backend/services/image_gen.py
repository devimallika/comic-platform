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

STYLE_BLOCK = (
    "Flat vector cartoon illustration, thick uniform black outlines, "
    "simple geometric character shapes, oversized expressive eyes, "
    "bright limited color palette (maximum 4-5 colors per scene), "
    "flat solid color fills with NO gradients and NO realistic shading, "
    "matte clean finish, clean plain solid-color background, "
    "slightly exaggerated proportions (bigger head, smaller body), "
    "friendly and approachable character design, "
    "modern editorial cartoon style, high quality, crisp lines"
)

CHARACTER_REF_STYLE_BLOCK = (
    "front-facing full body portrait, neutral friendly expression, arms slightly apart, "
    "flat vector cartoon illustration, thick uniform black outlines, "
    "simple geometric shapes, oversized expressive eyes, "
    "bright limited color palette, flat solid color fills, "
    "no gradients, matte clean finish, plain white background, "
    "slightly exaggerated proportions, modern editorial cartoon style"
)

STYLE_SUFFIXES = {
    "cartoon": STYLE_BLOCK,
    "anime": STYLE_BLOCK,
    "graphic-novel": STYLE_BLOCK,
}


def _truncate_words(text: str, max_words: int = 115) -> str:
    words = (text or "").strip().split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words])


def _resize_to_512_png(img_bytes: bytes) -> bytes:
    """Ensure every reference image passed to flux-2-dev is a 512x512 RGB PNG."""
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    if img.size != (512, 512):
        # Center-crop square then resize cleanly
        w, h = img.size
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        img = img.crop((left, top, left + side, top + side)).resize(
            (512, 512), Image.Resampling.LANCZOS
        )
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def build_panel_prompt(
    description: str,
    character_descriptions: List[str],
    style: str,
    character_names: Optional[List[str]] = None,
    has_reference_images: bool = False,
) -> str:
    """
    Build a FLUX.2-dev prompt structured as:
    [CHARACTER DESCRIPTIONS] + [SCENE/ACTION] + [STYLE BLOCK]
    """
    scene = (description or "Dynamic comic book scene").strip()

    if has_reference_images and character_names:
        intro_parts = [
            f"Image {idx + 1} is {name}."
            for idx, name in enumerate(character_names[:4])
        ]
        if character_descriptions:
            desc_joined = _truncate_words(
                " ".join(c.strip() for c in character_descriptions[:4] if c.strip()),
                max_words=100,
            )
            char_block = f"{' '.join(intro_parts)} {desc_joined}"
        else:
            char_block = " ".join(intro_parts)

        if len(character_names) == 1:
            consistency = (
                "Keep the character's face, hair, and outfit exactly the same as image 1."
            )
        else:
            consistency = (
                "Keep both characters' faces, hair, and outfits exactly matching their reference images."
                if len(character_names) == 2
                else "Keep all characters' faces, hair, and outfits exactly matching their reference images."
            )
        return f"{char_block} {scene} {consistency} {STYLE_BLOCK}"

    if character_descriptions:
        char_block = _truncate_words(
            " ".join(c.strip() for c in character_descriptions if c.strip()),
            max_words=115,
        )
        return f"{char_block} {scene} {STYLE_BLOCK}"

    return f"{scene} {STYLE_BLOCK}"


def build_character_ref_prompt(visual_description: str, style: str) -> str:
    char_block = _truncate_words(visual_description, max_words=115)
    return f"{char_block}, {CHARACTER_REF_STYLE_BLOCK}"


def build_cover_prompt(main_char_desc: str, genre: str, style: str, title: str) -> str:
    char_part = f"{_truncate_words(main_char_desc, max_words=95)}. " if main_char_desc else ""
    return (
        f"{char_part}{genre} comic book cover illustration, dramatic heroic pose, "
        f"open negative space at top for title. {STYLE_BLOCK}"
    )


async def _generate_cloudflare(
    prompt: str,
    width: int = 1024,
    height: int = 1024,
    steps: int = 25,
    reference_images: Optional[List[bytes]] = None,
) -> Optional[bytes]:
    if not settings.has_cloudflare:
        return None

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{settings.CF_ACCOUNT_ID}/ai/run/{settings.CF_MODEL}"
    )
    headers = {"Authorization": f"Bearer {settings.CF_API_TOKEN}"}

    data = {
        "prompt": prompt,
        "steps": str(steps),
        "width": str(width),
        "height": str(height),
    }

    files: List[Tuple[str, Tuple[str, bytes, str]]] = []
    for idx, img_bytes in enumerate((reference_images or [])[:4]):
        try:
            ref_png = _resize_to_512_png(img_bytes)
            files.append((f"input_image_{idx}", (f"ref_{idx}.png", ref_png, "image/png")))
        except Exception as exc:
            logger.warning("Skipping invalid reference image %d: %s", idx, exc)

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            if files:
                resp = await client.post(url, headers=headers, data=data, files=files)
            else:
                # multipart/form-data even for text-only flux-2-dev requests
                resp = await client.post(
                    url,
                    headers=headers,
                    files={k: (None, v) for k, v in data.items()},
                )

        if resp.status_code != 200:
            logger.warning("Cloudflare AI error %s: %s", resp.status_code, resp.text[:300])
            return None

        ct = resp.headers.get("content-type", "")
        if "image/" in ct:
            return resp.content

        body = resp.json()
        img_b64 = (body.get("result") or {}).get("image")
        if img_b64:
            return base64.b64decode(img_b64)
        logger.warning("Cloudflare response did not contain image bytes: %s", str(body)[:200])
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
    steps: int = 25,
    reference_images: Optional[List[bytes]] = None,
    prefer_ai_horde: bool = False,
    label: str = "DEMO ART",
    style: str = "graphic-novel",
) -> Tuple[bytes, str]:
    """
    Generate an image using Cloudflare Workers AI (flux-2-dev multipart/form-data)
    -> AI Horde -> placeholder art.
    Returns (png_bytes, provider_name).
    """
    if not prefer_ai_horde and settings.has_cloudflare:
        img = await _generate_cloudflare(
            prompt,
            width=width,
            height=height,
            steps=steps,
            reference_images=reference_images,
        )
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
