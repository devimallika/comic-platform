"""Cover generation & editing endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Cover, Project
from schemas.project import CoverOut, CoverUpdate
from services import compositor, storage
from workers import generation

router = APIRouter(prefix="/projects", tags=["cover"])


@router.post("/{project_id}/cover/generate", response_model=CoverOut)
async def generate_cover(project_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    cover = await generation.generate_cover_asset(db, project)
    return cover


@router.put("/{project_id}/cover", response_model=CoverOut)
async def update_cover(
    project_id: str, body: CoverUpdate, db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    cov_res = await db.execute(select(Cover).where(Cover.project_id == project_id))
    cover = cov_res.scalar_one_or_none()
    if cover is None:
        cover = Cover(
            project_id=project_id,
            title=project.title,
            subtitle=f"A {project.genre or 'comic'} story",
            issue_label="ISSUE #1",
            credits="Created with ComicForge AI",
        )
        db.add(cover)

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(cover, field, value)

    if cover.image_url:
        raw = await storage.download_bytes(cover.image_url)
        if raw:
            comp = compositor.composite_cover_bytes(
                raw,
                title=cover.title or project.title,
                subtitle=cover.subtitle or "",
                issue_label=cover.issue_label or "ISSUE #1",
                credits=cover.credits or "Created with ComicForge AI",
            )
            cover.composited_url = await storage.upload_bytes(
                comp, f"projects/{project_id}/cover.png", "image/png"
            )

    await db.commit()
    await db.refresh(cover)
    return cover
