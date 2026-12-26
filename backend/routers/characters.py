"""Character CRUD & reference turnaround sheet endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Character, Project
from schemas.character import CharacterOut, CharacterUpdate
from services import image_gen, storage, usage

router = APIRouter(prefix="/characters", tags=["characters"])


@router.put("/{character_id}", response_model=CharacterOut)
async def update_character(
    character_id: str, body: CharacterUpdate, db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Character).where(Character.id == character_id))
    char = res.scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=404, detail="Character not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(char, field, value)

    await db.commit()
    await db.refresh(char)
    return char


@router.post("/{character_id}/reference", response_model=CharacterOut)
async def generate_character_reference(character_id: str, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Character).where(Character.id == character_id))
    char = res.scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=404, detail="Character not found")

    proj_res = await db.execute(select(Project).where(Project.id == char.project_id))
    project = proj_res.scalar_one_or_none()
    style = project.style if project else "graphic-novel"

    prompt = image_gen.build_character_ref_prompt(char.description or char.name, style or "graphic-novel")
    img_bytes, provider = await image_gen.generate_image(
        prompt,
        width=512,
        height=512,
        steps=25,
        label=f"REF: {char.name.upper()}",
        style=style or "graphic-novel",
    )
    if provider in ("cloudflare", "ai_horde"):
        await usage.increment_usage(db, provider)

    url = await storage.upload_bytes(
        img_bytes, f"projects/{char.project_id}/characters/{char.id}_ref.png", "image/png"
    )
    char.reference_image_url = url
    await db.commit()
    await db.refresh(char)
    return char


@router.post("/{character_id}/reference/upload", response_model=CharacterOut)
async def upload_character_reference(
    character_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Character).where(Character.id == character_id))
    char = res.scalar_one_or_none()
    if not char:
        raise HTTPException(status_code=404, detail="Character not found")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    content_type = file.content_type or "image/png"
    ext = "png" if "png" in content_type else "jpg"
    url = await storage.upload_bytes(
        data,
        f"projects/{char.project_id}/characters/{char.id}_manual.{ext}",
        content_type=content_type,
    )
    char.reference_image_url = url
    await db.commit()
    await db.refresh(char)
    return char
