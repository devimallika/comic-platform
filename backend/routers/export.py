"""PDF & PNG export endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Panel, Project
from schemas.project import ExportRequest
from services import compositor, pdf_export, storage
from workers import generation

router = APIRouter(prefix="/projects", tags=["export"])


@router.post("/{project_id}/export")
async def export_project(
    project_id: str,
    body: ExportRequest,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    fmt = (body.format or "pdf").lower()
    if fmt not in ("pdf", "png"):
        raise HTTPException(status_code=400, detail="format must be 'pdf' or 'png'")

    # Cover bytes
    cover_bytes: Optional[bytes] = None
    if project.cover and (project.cover.composited_url or project.cover.image_url):
        cover_bytes = await storage.download_bytes(
            project.cover.composited_url or project.cover.image_url or ""
        )
    elif project.cover:
        cover = await generation.generate_cover_asset(db, project)
        cover_bytes = await storage.download_bytes(cover.composited_url or cover.image_url or "")

    # Gather panels lookup
    panels_by_id = {}
    for ch in project.chapters:
        for p in ch.panels:
            panels_by_id[p.id] = p

    # Compose each page at high quality (A4 ratio)
    page_bytes_list: List[bytes] = []
    page_urls: List[str] = []

    pages = sorted(project.pages, key=lambda pg: pg.page_number)
    if not pages and panels_by_id:
        # Fallback: auto-chunk all panels 4 per page
        all_panels = list(panels_by_id.values())
        for idx in range(0, len(all_panels), 4):
            chunk_bytes = []
            for p in all_panels[idx : idx + 4]:
                u = p.composited_url or p.image_url
                if u:
                    b = await storage.download_bytes(u)
                    if b:
                        chunk_bytes.append(b)
            page_png = compositor.compose_page_bytes(
                chunk_bytes,
                layout="2x2-grid",
                page_w=compositor.A4_WIDTH,
                page_h=compositor.A4_HEIGHT,
                page_number=(idx // 4) + 1,
            )
            page_bytes_list.append(page_png)
            url = await storage.upload_bytes(
                page_png, f"exports/{project_id}/page_{(idx // 4) + 1}.png", "image/png"
            )
            page_urls.append(url)
    else:
        for pg in pages:
            chunk_bytes = []
            for pid in pg.panel_ids or []:
                p = panels_by_id.get(pid)
                if not p:
                    continue
                u = p.composited_url or p.image_url
                if u:
                    b = await storage.download_bytes(u)
                    if b:
                        chunk_bytes.append(b)
            page_png = compositor.compose_page_bytes(
                chunk_bytes,
                layout=pg.layout or "2x2-grid",
                page_w=compositor.A4_WIDTH,
                page_h=compositor.A4_HEIGHT,
                page_number=pg.page_number,
            )
            page_bytes_list.append(page_png)
            url = await storage.upload_bytes(
                page_png, f"exports/{project_id}/page_{pg.page_number}.png", "image/png"
            )
            pg.image_url = url
            page_urls.append(url)
        await db.commit()

    if fmt == "png":
        return {
            "format": "png",
            "project_id": project_id,
            "page_count": len(page_urls),
            "urls": page_urls,
        }

    pdf_bytes = pdf_export.build_comic_pdf(
        cover_bytes=cover_bytes,
        page_images_bytes=page_bytes_list,
        title=project.title,
    )
    pdf_url = await storage.upload_bytes(
        pdf_bytes, f"exports/{project_id}.pdf", content_type="application/pdf"
    )
    return {
        "format": "pdf",
        "project_id": project_id,
        "page_count": len(page_bytes_list) + (1 if cover_bytes else 0),
        "download_url": pdf_url,
        "size_bytes": len(pdf_bytes),
    }
