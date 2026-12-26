"""Panel generation, editing, and bubble position endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Chapter, Panel, Project
from schemas.panel import BubblesUpdate, PanelOut, PanelUpdate
from services import compositor, storage
from workers import generation

router = APIRouter(tags=["panels"])


@router.post("/projects/{project_id}/panels/generate-all")
async def generate_all_panels(project_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Ensure every character has a 512x512 reference portrait before generating panels
    for character in project.characters:
        if not character.reference_image_url:
            await generation.generate_character_reference_asset(db, project, character)

    chars_by_id = {c.id: c for c in project.characters}
    generated = []
    for ch in project.chapters:
        for panel in ch.panels:
            url, provider = await generation.generate_single_panel_asset(
                db, project, panel, chars_by_id
            )
            generated.append({"panel_id": panel.id, "image_url": url, "provider": provider})

    project.status = "complete"
    await db.commit()
    return {"project_id": project_id, "count": len(generated), "panels": generated}


@router.post("/panels/{panel_id}/regenerate", response_model=PanelOut)
async def regenerate_panel(panel_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Panel).where(Panel.id == panel_id))
    panel = res.scalar_one_or_none()
    if not panel:
        raise HTTPException(status_code=404, detail="Panel not found")

    ch_res = await db.execute(select(Chapter).where(Chapter.id == panel.chapter_id))
    chapter = ch_res.scalar_one()
    proj_res = await db.execute(select(Project).where(Project.id == chapter.project_id))
    project = proj_res.scalar_one()

    # Ensure every character has a 512x512 reference portrait before generating panels
    for character in project.characters:
        if not character.reference_image_url:
            await generation.generate_character_reference_asset(db, project, character)

    chars_by_id = {c.id: c for c in project.characters}
    await generation.generate_single_panel_asset(db, project, panel, chars_by_id)
    await db.refresh(panel)
    return panel


@router.put("/panels/{panel_id}", response_model=PanelOut)
async def update_panel(
    panel_id: str, body: PanelUpdate, db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Panel).where(Panel.id == panel_id))
    panel = res.scalar_one_or_none()
    if not panel:
        raise HTTPException(status_code=404, detail="Panel not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(panel, field, value)

    # Re-composite bubbles onto raw image if available
    if panel.image_url:
        raw_bytes = await storage.download_bytes(panel.image_url)
        if raw_bytes:
            ch_res = await db.execute(select(Chapter).where(Chapter.id == panel.chapter_id))
            chapter = ch_res.scalar_one()
            comp_bytes = compositor.composite_panel_bytes(
                raw_bytes,
                panel.bubble_positions or [],
                dialogue=panel.dialogue or "",
                narration=panel.narration or "",
                sfx=panel.sfx or "",
            )
            panel.composited_url = await storage.upload_bytes(
                comp_bytes,
                f"projects/{chapter.project_id}/panels/{panel.id}_composited.png",
                "image/png",
            )

    await db.commit()
    await db.refresh(panel)
    return panel


@router.put("/panels/{panel_id}/bubbles", response_model=PanelOut)
async def update_panel_bubbles(
    panel_id: str, body: BubblesUpdate, db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Panel).where(Panel.id == panel_id))
    panel = res.scalar_one_or_none()
    if not panel:
        raise HTTPException(status_code=404, detail="Panel not found")

    panel.bubble_positions = body.bubble_positions

    if panel.image_url:
        raw_bytes = await storage.download_bytes(panel.image_url)
        if raw_bytes:
            ch_res = await db.execute(select(Chapter).where(Chapter.id == panel.chapter_id))
            chapter = ch_res.scalar_one()
            comp_bytes = compositor.composite_panel_bytes(
                raw_bytes,
                panel.bubble_positions,
                dialogue=panel.dialogue or "",
                narration=panel.narration or "",
                sfx=panel.sfx or "",
            )
            panel.composited_url = await storage.upload_bytes(
                comp_bytes,
                f"projects/{chapter.project_id}/panels/{panel.id}_composited.png",
                "image/png",
            )

    await db.commit()
    await db.refresh(panel)
    return panel
