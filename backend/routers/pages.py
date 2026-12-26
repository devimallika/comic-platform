"""Page layout grouping & composition endpoints."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Page, Panel, Project
from schemas.page import PageCreate, PageOut, PageUpdate
from services import compositor, storage

router = APIRouter(tags=["pages"])


@router.post("/projects/{project_id}/pages", response_model=PageOut, status_code=201)
async def create_page(
    project_id: str, body: PageCreate, db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    next_num = body.page_number or (len(project.pages) + 1)
    page = Page(
        project_id=project_id,
        page_number=next_num,
        layout=body.layout,
        panel_ids=body.panel_ids,
        layout_config=body.layout_config,
    )
    db.add(page)
    await db.commit()
    await db.refresh(page)
    return page


@router.put("/pages/{page_id}", response_model=PageOut)
async def update_page(
    page_id: str, body: PageUpdate, db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Page).where(Page.id == page_id))
    page = res.scalar_one_or_none()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(page, field, value)

    await db.commit()
    await db.refresh(page)
    return page


@router.post("/pages/{page_id}/compose", response_model=PageOut)
async def compose_page(page_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Page).where(Page.id == page_id))
    page = res.scalar_one_or_none()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    panel_bytes_list: List[bytes] = []
    for pid in page.panel_ids or []:
        pres = await db.execute(select(Panel).where(Panel.id == pid))
        panel = pres.scalar_one_or_none()
        if not panel:
            continue
        url = panel.composited_url or panel.image_url
        if url:
            data = await storage.download_bytes(url)
            if data:
                panel_bytes_list.append(data)

    # Preview size (half A4 for snappy rendering)
    page_png = compositor.compose_page_bytes(
        panel_bytes_list,
        layout=page.layout,
        page_w=1240,
        page_h=1754,
        gap=20,
        margin=32,
        page_number=page.page_number,
    )
    page.image_url = await storage.upload_bytes(
        page_png, f"projects/{page.project_id}/pages/page_{page.page_number}.png", "image/png"
    )
    await db.commit()
    await db.refresh(page)
    return page


@router.delete("/pages/{page_id}")
async def delete_page(page_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Page).where(Page.id == page_id))
    page = res.scalar_one_or_none()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    await db.delete(page)
    await db.commit()
    return {"deleted": True, "id": page_id}
