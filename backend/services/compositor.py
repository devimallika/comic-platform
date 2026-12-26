"""Pillow compositor: speech bubbles, captions, SFX, comic pages, and covers."""
from __future__ import annotations

import io
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from config import settings

# A4 @ 300 DPI for print export, scaled version for fast preview
A4_WIDTH = 2480
A4_HEIGHT = 3508

GRID_LAYOUTS: Dict[str, Tuple[int, int]] = {
    "3x2-grid": (3, 2),
    "2x2-grid": (2, 2),
    "2x3-grid": (2, 3),
    "full-bleed": (1, 1),
}


def load_font(size: int, kind: str = "dialogue") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    fonts_dir = Path(settings.FONTS_DIR)
    preferred: List[str] = []
    if kind == "sfx":
        preferred.extend(
            [
                str(fonts_dir / "Bangers-Regular.ttf"),
                "C:/Windows/Fonts/impact.ttf",
                "C:/Windows/Fonts/arialbd.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            ]
        )
    else:
        preferred.extend(
            [
                str(fonts_dir / "ComicNeue-Bold.ttf"),
                "C:/Windows/Fonts/comicbd.ttf",
                "C:/Windows/Fonts/comic.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            ]
        )

    for candidate in preferred:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap_text(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int
) -> List[str]:
    words = text.split()
    if not words:
        return []
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def default_bubbles_for_panel(
    dialogue: str = "", narration: str = "", sfx: str = ""
) -> List[Dict[str, Any]]:
    """Create sensible default normalized bubble positions (0..1 coords)."""
    bubbles: List[Dict[str, Any]] = []
    if narration and narration.strip():
        bubbles.append(
            {
                "id": "caption-1",
                "type": "caption",
                "text": narration.strip(),
                "x": 0.04,
                "y": 0.04,
                "w": 0.56,
                "h": 0.14,
            }
        )
    if dialogue and dialogue.strip():
        bubbles.append(
            {
                "id": "speech-1",
                "type": "speech",
                "text": dialogue.strip(),
                "x": 0.08,
                "y": 0.72,
                "w": 0.52,
                "h": 0.21,
                "tailX": 0.34,
                "tailY": 0.65,
            }
        )
    if sfx and sfx.strip():
        bubbles.append(
            {
                "id": "sfx-1",
                "type": "sfx",
                "text": sfx.strip().upper(),
                "x": 0.58,
                "y": 0.16,
                "w": 0.36,
                "h": 0.16,
            }
        )
    return bubbles


def composite_panel_bytes(
    image_bytes: bytes,
    bubble_positions: List[Dict[str, Any]],
    dialogue: str = "",
    narration: str = "",
    sfx: str = "",
) -> bytes:
    """Render speech bubbles, captions, and SFX onto a panel image."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    width, height = img.size
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    bubbles = bubble_positions or default_bubbles_for_panel(dialogue, narration, sfx)

    for b in bubbles:
        btype = (b.get("type") or "speech").lower()
        text = (b.get("text") or "").strip()
        if not text:
            if btype == "speech":
                text = (dialogue or "").strip()
            elif btype == "caption":
                text = (narration or "").strip()
            elif btype == "sfx":
                text = (sfx or "").strip().upper()
        if not text:
            continue

        x = int(float(b.get("x", 0.08)) * width)
        y = int(float(b.get("y", 0.08)) * height)
        w = max(80, int(float(b.get("w", 0.45)) * width))
        h = max(48, int(float(b.get("h", 0.18)) * height))
        x = max(8, min(x, width - w - 8))
        y = max(8, min(y, height - h - 8))

        if btype == "speech":
            # Tail triangle pointing toward character
            tail_x = int(float(b.get("tailX", (x + w * 0.45) / width)) * width)
            tail_y = int(float(b.get("tailY", (y + h + 38) / height)) * height)
            anchor_x = max(x + 28, min(x + w - 28, tail_x))
            anchor_y = y if tail_y < y else y + h
            draw.polygon(
                [(anchor_x - 16, anchor_y), (anchor_x + 16, anchor_y), (tail_x, tail_y)],
                fill=(255, 255, 255, 248),
                outline=(15, 15, 15, 255),
            )
            draw.rounded_rectangle(
                [x, y, x + w, y + h],
                radius=22,
                fill=(255, 255, 255, 250),
                outline=(15, 15, 15, 255),
                width=4,
            )
            font = load_font(max(18, width // 36), kind="dialogue")
            lines = _wrap_text(draw, text, font, w - 36)
            line_h = max(24, width // 28)
            total_h = len(lines) * line_h
            ty = y + max(10, (h - total_h) // 2)
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=font)
                lw = bbox[2] - bbox[0]
                draw.text((x + (w - lw) // 2, ty), line, fill=(15, 15, 15, 255), font=font)
                ty += line_h

        elif btype == "caption":
            draw.rectangle(
                [x, y, x + w, y + h],
                fill=(254, 243, 199, 248),
                outline=(15, 15, 15, 255),
                width=4,
            )
            font = load_font(max(17, width // 40), kind="dialogue")
            lines = _wrap_text(draw, text, font, w - 32)
            line_h = max(22, width // 31)
            ty = y + max(10, (h - len(lines) * line_h) // 2)
            for line in lines:
                draw.text((x + 16, ty), line, fill=(24, 24, 27, 255), font=font)
                ty += line_h

        elif btype == "sfx":
            font = load_font(max(36, width // 14), kind="sfx")
            text_up = text.upper()
            bbox = draw.textbbox((0, 0), text_up, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            tx = x + max(0, (w - tw) // 2)
            ty = y + max(0, (h - th) // 2)
            # Comic outline stroke effect
            for dx in (-4, 0, 4):
                for dy in (-4, 0, 4):
                    if dx != 0 or dy != 0:
                        draw.text((tx + dx, ty + dy), text_up, fill=(15, 15, 15, 255), font=font)
            draw.text((tx, ty), text_up, fill=(250, 204, 21, 255), font=font)

    composited = Image.alpha_composite(img, overlay).convert("RGB")
    out = io.BytesIO()
    composited.save(out, format="PNG", optimize=True)
    return out.getvalue()


def _fit_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Resize and center-crop an image to fill target_w x target_h."""
    src_w, src_h = img.size
    scale = max(target_w / max(src_w, 1), target_h / max(src_h, 1))
    new_w = max(1, int(src_w * scale))
    new_h = max(1, int(src_h * scale))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def compose_page_bytes(
    panel_images: List[bytes],
    layout: str = "2x2-grid",
    page_w: int = A4_WIDTH,
    page_h: int = A4_HEIGHT,
    gap: int = 36,
    margin: int = 60,
    page_number: Optional[int] = None,
) -> bytes:
    """Arrange panel images into an A4 comic page PNG."""
    canvas = Image.new("RGB", (page_w, page_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    cols, rows = GRID_LAYOUTS.get(layout, (2, 2))
    if layout == "full-bleed":
        margin = 0
        gap = 0

    usable_w = page_w - 2 * margin - gap * (cols - 1)
    usable_h = page_h - 2 * margin - gap * (rows - 1) - (60 if page_number else 0)
    cell_w = usable_w // cols
    cell_h = usable_h // rows

    max_slots = cols * rows
    for idx in range(max_slots):
        col = idx % cols
        row = idx // cols
        x = margin + col * (cell_w + gap)
        y = margin + row * (cell_h + gap)
        if idx < len(panel_images):
            pimg = Image.open(io.BytesIO(panel_images[idx])).convert("RGB")
            fitted = _fit_cover(pimg, cell_w, cell_h)
            canvas.paste(fitted, (x, y))
        else:
            draw.rectangle([x, y, x + cell_w, y + cell_h], fill=(241, 245, 249))
        if layout != "full-bleed":
            draw.rectangle([x, y, x + cell_w, y + cell_h], outline=(15, 15, 15), width=6)

    if page_number is not None and layout != "full-bleed":
        font = load_font(42, kind="dialogue")
        label = str(page_number)
        bbox = draw.textbbox((0, 0), label, font=font)
        lw = bbox[2] - bbox[0]
        draw.text(((page_w - lw) // 2, page_h - 85), label, fill=(60, 60, 60), font=font)

    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()


def composite_cover_bytes(
    image_bytes: bytes,
    title: str,
    subtitle: str = "",
    issue_label: str = "ISSUE #1",
    credits: str = "Created with ComicForge AI",
) -> bytes:
    """Composite bold comic cover typography onto cover artwork (A4 ratio)."""
    base = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    cover = _fit_cover(base, 1240, 1754)
    draw = ImageDraw.Draw(cover, "RGBA")

    # Top dark masthead gradient
    for y in range(460):
        alpha = int(215 * (1 - y / 460))
        draw.line([(0, y), (cover.width, y)], fill=(10, 10, 18, alpha))

    # Bottom gradient for credits
    for y in range(cover.height - 220, cover.height):
        alpha = int(210 * ((y - (cover.height - 220)) / 220))
        draw.line([(0, y), (cover.width, y)], fill=(10, 10, 18, alpha))

    # Outer border
    draw.rectangle([18, 18, cover.width - 18, cover.height - 18], outline=(250, 204, 21, 255), width=8)

    # Issue badge
    badge_font = load_font(34, kind="sfx")
    badge = (issue_label or "ISSUE #1").upper()
    bb = draw.textbbox((0, 0), badge, font=badge_font)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle([54, 52, 54 + bw + 44, 52 + bh + 24], radius=10, fill=(220, 38, 38, 255), outline=(255, 255, 255, 255), width=4)
    draw.text((76, 60), badge, fill=(255, 255, 255, 255), font=badge_font)

    # Title
    title_font = load_font(104, kind="sfx")
    title_lines = textwrap.wrap((title or "UNTITLED COMIC").upper(), width=18)[:2]
    ty = 155
    for line in title_lines:
        tb = draw.textbbox((0, 0), line, font=title_font)
        tw = tb[2] - tb[0]
        tx = (cover.width - tw) // 2
        for dx, dy in ((-5, -5), (5, -5), (-5, 5), (5, 5), (0, 6)):
            draw.text((tx + dx, ty + dy), line, fill=(10, 10, 15, 255), font=title_font)
        draw.text((tx, ty), line, fill=(250, 204, 21, 255), font=title_font)
        ty += 116

    # Subtitle
    if subtitle:
        sub_font = load_font(42, kind="dialogue")
        sb = draw.textbbox((0, 0), subtitle, font=sub_font)
        sw = sb[2] - sb[0]
        draw.text(((cover.width - sw) // 2, ty + 14), subtitle, fill=(255, 255, 255, 245), font=sub_font)

    # Credits
    cred_font = load_font(30, kind="dialogue")
    cred_text = credits or "Created with ComicForge AI"
    cb = draw.textbbox((0, 0), cred_text, font=cred_font)
    cw = cb[2] - cb[0]
    draw.text(((cover.width - cw) // 2, cover.height - 96), cred_text, fill=(226, 232, 240, 240), font=cred_font)

    out = io.BytesIO()
    cover.save(out, format="PNG", optimize=True)
    return out.getvalue()
