"""Projects CRUD + full generation pipeline + SSE progress endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from database import get_db
from models import Project
from routers.auth import get_current_user_id
from schemas.project import (
    ProjectCreate,
    ProjectDetailOut,
    ProjectSummaryOut,
    ProjectUpdate,
)
from workers import generation

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectDetailOut, status_code=201)
async def create_project(
    body: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    user_id: Optional[str] = Depends(get_current_user_id),
):
    title = (body.title or "").strip() or " ".join(body.story_prompt.split()[:5]).title() or "Untitled Comic"
    project = Project(
        user_id=user_id,
        title=title[:120],
        genre=body.genre or "adventure",
        style=body.style or "graphic-novel",
        story_prompt=body.story_prompt,
        status="draft",
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("", response_model=List[ProjectSummaryOut])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    user_id: Optional[str] = Depends(get_current_user_id),
):
    stmt = select(Project).order_by(Project.updated_at.desc())
    if user_id:
        stmt = stmt.where((Project.user_id == user_id) | (Project.user_id.is_(None)))
    result = await db.execute(stmt)
    projects = result.scalars().all()
    summaries: List[ProjectSummaryOut] = []
    for p in projects:
        panel_count = sum(len(ch.panels) for ch in p.chapters)
        summaries.append(
            ProjectSummaryOut(
                id=p.id,
                user_id=p.user_id,
                title=p.title,
                genre=p.genre,
                style=p.style,
                story_prompt=p.story_prompt,
                status=p.status,
                tone=p.tone,
                created_at=p.created_at,
                updated_at=p.updated_at,
                cover=p.cover,
                panel_count=panel_count,
                character_count=len(p.characters),
            )
        )
    return summaries


@router.get("/{project_id}", response_model=ProjectDetailOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectDetailOut)
async def update_project(
    project_id: str, body: ProjectUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(project, field, value)

    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}")
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.delete(project)
    await db.commit()
    return {"deleted": True, "id": project_id}


@router.post("/{project_id}/generate")
async def trigger_full_generation(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    project.status = "generating"
    await db.commit()
    background_tasks.add_task(generation.run_full_generation_pipeline, project_id)
    return {"status": "generating", "project_id": project_id}


@router.get("/{project_id}/events")
async def project_events(project_id: str):
    """Server-Sent Events stream for real-time generation progress."""
    return EventSourceResponse(generation.event_stream(project_id))
