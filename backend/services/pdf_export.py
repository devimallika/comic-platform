"""PDF export service using FPDF2."""
from __future__ import annotations

import io
import tempfile
from pathlib import Path
from typing import List, Optional

from fpdf import FPDF
from PIL import Image


def build_comic_pdf(
    cover_bytes: Optional[bytes],
    page_images_bytes: List[bytes],
    title: str = "ComicForge Comic",
) -> bytes:
    """Assemble cover (page 1) and composed A4 pages into a PDF using FPDF2."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.set_title(title)
    pdf.set_margins(0, 0, 0)

    def _add_image_page(img_bytes: bytes) -> None:
        pdf.add_page()
        # Normalize to RGB JPEG to keep PDF file size compact (5-15 MB range)
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp_path = Path(tmp.name)
            img.save(tmp_path, format="JPEG", quality=88, optimize=True)
        try:
            pdf.image(str(tmp_path), x=0, y=0, w=210, h=297)
        finally:
            tmp_path.unlink(missing_ok=True)

    if cover_bytes:
        _add_image_page(cover_bytes)

    for page_bytes in page_images_bytes:
        _add_image_page(page_bytes)

    if not cover_bytes and not page_images_bytes:
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 24)
        pdf.set_xy(20, 120)
        pdf.cell(170, 15, title[:60], align="C")

    raw = pdf.output()
    return bytes(raw)
