"""Story generation and revision endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Character, Project
from schemas.character import CharacterOut
from schemas.project import ProjectDetailOut, StoryReviseRequest
from services import llm, usage
from workers import generation

router = APIRouter(prefix="/projects", tags=["story"])


@router.post("/{project_id}/story", response_model=ProjectDetailOut)
async def generate_story(project_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    story_data, provider = await llm.generate_story_json(
        project.story_prompt or project.title,
        genre=project.genre or "adventure",
        style=project.style or "graphic-novel",
        title=project.title,
    )
    if provider in ("gemini", "groq"):
        await usage.increment_usage(db, provider)

    await generation.persist_story_to_db(db, project, story_data, replace_existing=True)
    res = await db.execute(select(Project).where(Project.id == project_id))
    return res.scalar_one()


@router.post("/{project_id}/characters", response_model=list[CharacterOut])
async def generate_characters(project_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    chars_data, provider = await llm.generate_characters_json(
        project.story_prompt or project.title,
        genre=project.genre or "adventure",
        style=project.style or "graphic-novel",
    )
    if provider in ("gemini", "groq"):
        await usage.increment_usage(db, provider)

    created: list[Character] = []
    for c in chars_data:
        char = Character(
            project_id=project.id,
            name=c.get("name", "Unnamed"),
            role=c.get("role", "supporting"),
            age=str(c.get("age", "")) if c.get("age") is not None else None,
            personality=c.get("personality", ""),
            description=c.get("visual_description") or c.get("description", ""),
        )
        db.add(char)
        created.append(char)

    await db.commit()
    for char in created:
        await db.refresh(char)
    return created


@router.post("/{project_id}/story/revise", response_model=ProjectDetailOut)
async def revise_story(
    project_id: str,
    body: StoryReviseRequest,
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Project).where(Project.id == project_id))
    project = res.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    story_data, provider = await llm.generate_story_json(
        project.story_prompt or project.title,
        genre=project.genre or "adventure",
        style=project.style or "graphic-novel",
        title=project.title,
        feedback=body.feedback,
    )
    if provider in ("gemini", "groq"):
        await usage.increment_usage(db, provider)

    await generation.persist_story_to_db(db, project, story_data, replace_existing=True)
    res = await db.execute(select(Project).where(Project.id == project_id))
    return res.scalar_one()
