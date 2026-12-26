"""Step-by-step 5-stage Wizard API endpoints."""
from __future__ import annotations

import asyncio
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

import database
from database import get_db
from models import Character, Cover, Page, Panel, Project
from routers.auth import get_current_user_id
from services import llm, usage
from workers import generation

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/projects/{project_id}/steps", tags=["wizard-steps"])


class LayoutStepBody(BaseModel):
    layout: str = "2x2-grid"


async def _load_project(db: AsyncSession, project_id: str) -> Project:
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# ---------------------------------------------------------------------------
# STEP 1: STORY
# ---------------------------------------------------------------------------
@router.post("/story")
@router.post("/story/regenerate")
async def step_story(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    _: Optional[str] = Depends(get_current_user_id),
):
    project = await _load_project(db, project_id)
    story_data, provider = await llm.generate_story_json(
        project.story_prompt or project.title,
        genre=project.genre or "adventure",
        style=project.style or "graphic-novel",
        title=project.title,
    )
    if provider in ("gemini", "groq"):
        await usage.increment_usage(db, provider)

    await generation.persist_story_to_db(db, project, story_data, replace_existing=True)
    project = await _load_project(db, project_id)
    total_panels = sum(len(ch.panels) for ch in project.chapters)
    return {
        "status": "done",
        "provider": provider,
        "data": {
            "title": project.title,
            "genre": project.genre,
            "tone": project.tone,
            "chapters": len(project.chapters),
            "total_panels": total_panels,
        },
    }


# ---------------------------------------------------------------------------
# STEP 2: CHARACTERS (Generate 512x512 reference portraits with FLUX.2-dev)
# ---------------------------------------------------------------------------
@router.post("/characters")
@router.post("/characters/regenerate")
async def step_characters(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    _: Optional[str] = Depends(get_current_user_id),
):
    project = await _load_project(db, project_id)

    # If no characters exist yet, generate story first so cast matches story
    if not project.characters:
        chars_data, llm_provider = await llm.generate_characters_json(
            project.story_prompt or project.title,
            genre=project.genre or "adventure",
            style=project.style or "graphic-novel",
        )
        if llm_provider in ("gemini", "groq"):
            await usage.increment_usage(db, llm_provider)
        for c in chars_data:
            db.add(
                Character(
                    project_id=project.id,
                    name=c.get("name", "Unnamed"),
                    role=c.get("role", "supporting"),
                    age=str(c.get("age", "")) if c.get("age") is not None else None,
                    personality=c.get("personality", ""),
                    description=c.get("visual_description") or c.get("description", ""),
                )
            )
        await db.commit()
        project = await _load_project(db, project_id)

    results = []
    for character in project.characters:
        url, provider = await generation.generate_character_reference_asset(
            db, project, character
        )
        results.append(
            {
                "id": character.id,
                "name": character.name,
                "role": character.role,
                "description": character.description,
                "reference_image_url": url,
                "provider": provider,
            }
        )

    return {"status": "done", "data": {"characters": results}}


# ---------------------------------------------------------------------------
# STEP 3: PANELS (Parallel max 3 concurrent, with character references + SSE)
# ---------------------------------------------------------------------------
@router.post("/panels")
async def step_panels(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    _: Optional[str] = Depends(get_current_user_id),
):
    project = await _load_project(db, project_id)

    # Ensure every character has a reference portrait first
    for character in project.characters:
        if not character.reference_image_url:
            await generation.generate_character_reference_asset(db, project, character)

    project = await _load_project(db, project_id)
    panels: List[Panel] = []
    for ch in project.chapters:
        panels.extend(ch.panels)

    if not panels:
        raise HTTPException(
            status_code=400, detail="No panels found. Run Step 1 (Story) first."
        )

    total = len(panels)
    semaphore = asyncio.Semaphore(3)
    panel_ids = [p.id for p in panels]
    completed = 0
    results = []
    lock = asyncio.Lock()

    async def _gen_one(idx: int, pid: str):
        nonlocal completed
        async with semaphore:
            async with database.AsyncSessionLocal() as task_db:
                proj = await _load_project(task_db, project_id)
                pres = await task_db.execute(select(Panel).where(Panel.id == pid))
                panel = pres.scalar_one()
                chars_by_id = {c.id: c for c in proj.characters}
                try:
                    url, provider = await generation.generate_single_panel_asset(
                        task_db, proj, panel, chars_by_id
                    )
                    async with lock:
                        completed += 1
                        pct = int((completed / total) * 100)
                        results.append(
                            {
                                "panel_id": pid,
                                "panel_number": idx,
                                "image_url": url,
                                "provider": provider,
                                "status": "complete",
                            }
                        )
                    await generation.emit_event(
                        project_id,
                        f"panel_{idx}_done",
                        {
                            "stage": "panels",
                            "panel": completed,
                            "total": total,
                            "panel_id": pid,
                            "provider": provider,
                            "progress": pct,
                        },
                    )
                except Exception as exc:
                    logger.exception("Step panel %s failed: %s", pid, exc)
                    panel.status = "failed"
                    await task_db.commit()
                    async with lock:
                        completed += 1
                        results.append(
                            {"panel_id": pid, "panel_number": idx, "status": "failed"}
                        )

    await asyncio.gather(*[_gen_one(i + 1, pid) for i, pid in enumerate(panel_ids)])
    await generation.emit_event(
        project_id, "complete", {"stage": "panels_done", "progress": 100}
    )
    return {
        "status": "done",
        "data": {"panels": sorted(results, key=lambda r: r["panel_number"])},
    }


# ---------------------------------------------------------------------------
# STEP 4: LAYOUT (Auto-arrange panels into pages)
# ---------------------------------------------------------------------------
@router.post("/layout")
async def step_layout(
    project_id: str,
    body: LayoutStepBody = LayoutStepBody(),
    db: AsyncSession = Depends(get_db),
    _: Optional[str] = Depends(get_current_user_id),
):
    project = await _load_project(db, project_id)
    layout = body.layout or "2x2-grid"
    per_page = {"full-bleed": 1, "2x2-grid": 4, "3x2-grid": 6, "2x3-grid": 6}.get(
        layout, 4
    )

    all_panel_ids = [p.id for ch in project.chapters for p in ch.panels]
    await db.execute(delete(Page).where(Page.project_id == project.id))

    created_pages = []
    for idx in range(0, len(all_panel_ids), per_page):
        chunk = all_panel_ids[idx : idx + per_page]
        page = Page(
            project_id=project.id,
            page_number=(idx // per_page) + 1,
            layout=layout,
            panel_ids=chunk,
        )
        db.add(page)
        await db.flush()
        created_pages.append(
            {
                "id": page.id,
                "page_number": page.page_number,
                "layout": page.layout,
                "panel_ids": page.panel_ids,
            }
        )

    await db.commit()
    return {"status": "done", "data": {"pages": created_pages}}


# ---------------------------------------------------------------------------
# STEP 5: COVER (FLUX.2-dev 1024x1536 portrait with main character reference)
# ---------------------------------------------------------------------------
@router.post("/cover")
@router.post("/cover/regenerate")
async def step_cover(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    _: Optional[str] = Depends(get_current_user_id),
):
    project = await _load_project(db, project_id)
    cover: Cover = await generation.generate_cover_asset(db, project)
    project.status = "complete"
    await db.commit()
    return {
        "status": "done",
        "data": {
            "id": cover.id,
            "title": cover.title,
            "subtitle": cover.subtitle,
            "issue_label": cover.issue_label,
            "cover_url": cover.composited_url or cover.image_url,
            "image_url": cover.image_url,
            "composited_url": cover.composited_url,
        },
    }
