"""Background generation pipeline with SSE progress event queues."""
from __future__ import annotations

import asyncio
import logging
from typing import Any, AsyncGenerator, Dict, List

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

import database
from config import settings
from models import Chapter, Character, Cover, Page, Panel, Project
from services import compositor, image_gen, llm, storage, usage

logger = logging.getLogger(__name__)

# In-memory SSE subscriber queues keyed by project_id
_subscribers: Dict[str, List[asyncio.Queue[Dict[str, Any]]]] = {}


def subscribe(project_id: str) -> asyncio.Queue[Dict[str, Any]]:
    queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue()
    _subscribers.setdefault(project_id, []).append(queue)
    return queue


def unsubscribe(project_id: str, queue: asyncio.Queue[Dict[str, Any]]) -> None:
    queues = _subscribers.get(project_id)
    if queues and queue in queues:
        queues.remove(queue)
    if queues == []:
        _subscribers.pop(project_id, None)


async def emit_event(project_id: str, event: str, data: Dict[str, Any]) -> None:
    payload = {"event": event, "data": data}
    for queue in list(_subscribers.get(project_id, [])):
        await queue.put(payload)


async def event_stream(project_id: str) -> AsyncGenerator[Dict[str, Any], None]:
    queue = subscribe(project_id)
    try:
        yield {"event": "connected", "data": {"project_id": project_id}}
        while True:
            try:
                msg = await asyncio.wait_for(queue.get(), timeout=25.0)
                yield msg
                if msg["event"] in ("complete", "error"):
                    break
            except asyncio.TimeoutError:
                yield {"event": "ping", "data": {"project_id": project_id}}
    finally:
        unsubscribe(project_id, queue)


async def persist_story_to_db(
    db: AsyncSession,
    project: Project,
    story_data: Dict[str, Any],
    replace_existing: bool = True,
) -> None:
    """Save generated characters, chapters, panels, default pages, and cover stub."""
    if replace_existing:
        await db.execute(delete(Character).where(Character.project_id == project.id))
        await db.execute(delete(Chapter).where(Chapter.project_id == project.id))
        await db.execute(delete(Page).where(Page.project_id == project.id))

    if story_data.get("title"):
        project.title = story_data["title"]
    if story_data.get("tone"):
        project.tone = story_data["tone"]

    # Save characters & map lowercase name -> id
    char_map: Dict[str, str] = {}
    for c in story_data.get("characters", []):
        char = Character(
            project_id=project.id,
            name=c.get("name", "Unnamed"),
            role=c.get("role", "supporting"),
            age=str(c.get("age", "")) if c.get("age") is not None else None,
            personality=c.get("personality", ""),
            description=c.get("visual_description") or c.get("description", ""),
        )
        db.add(char)
        await db.flush()
        char_map[char.name.lower()] = char.id

    # Save chapters & panels
    all_panel_ids: List[str] = []
    for ch_idx, ch_data in enumerate(story_data.get("chapters", []), start=1):
        chapter = Chapter(
            project_id=project.id,
            chapter_number=ch_idx,
            title=ch_data.get("title", f"Chapter {ch_idx}"),
        )
        db.add(chapter)
        await db.flush()

        panel_counter = 0
        for sc_idx, sc_data in enumerate(ch_data.get("scenes", []), start=1):
            for p_data in sc_data.get("panels", []):
                panel_counter += 1
                present_names = p_data.get("characters_present") or []
                present_ids = [
                    char_map[name.lower()]
                    for name in present_names
                    if isinstance(name, str) and name.lower() in char_map
                ]
                dialogue = p_data.get("dialogue") or ""
                narration = p_data.get("narration") or ""
                sfx = p_data.get("sfx") or ""
                bubbles = compositor.default_bubbles_for_panel(dialogue, narration, sfx)

                panel = Panel(
                    chapter_id=chapter.id,
                    scene_number=sc_idx,
                    panel_number=panel_counter,
                    description=p_data.get("description", ""),
                    dialogue=dialogue,
                    narration=narration,
                    sfx=sfx,
                    bubble_positions=bubbles,
                    character_ids=present_ids,
                    style=project.style or "graphic-novel",
                    status="pending",
                )
                db.add(panel)
                await db.flush()
                all_panel_ids.append(panel.id)

    # Auto-group panels into pages (2x2-grid = 4 panels per page)
    chunk_size = 4
    for page_idx in range(0, len(all_panel_ids), chunk_size):
        chunk = all_panel_ids[page_idx : page_idx + chunk_size]
        page = Page(
            project_id=project.id,
            page_number=(page_idx // chunk_size) + 1,
            layout="2x2-grid",
            panel_ids=chunk,
        )
        db.add(page)

    # Ensure cover record exists
    existing_cover = await db.execute(select(Cover).where(Cover.project_id == project.id))
    if existing_cover.scalar_one_or_none() is None:
        db.add(
            Cover(
                project_id=project.id,
                title=project.title,
                subtitle=f"A {project.genre or 'comic'} story",
                issue_label="ISSUE #1",
                credits="Created with ComicForge AI",
            )
        )

    await db.commit()


async def generate_character_reference_asset(
    db: AsyncSession,
    project: Project,
    character: Character,
) -> tuple[str, str]:
    """Generate a 512x512 front-facing hero portrait reference sheet for a character."""
    style = project.style or "graphic-novel"
    prompt = image_gen.build_character_ref_prompt(
        character.description or character.name, style
    )
    img_bytes, provider = await image_gen.generate_image(
        prompt,
        width=512,
        height=512,
        steps=25,
        label=f"REF: {character.name.upper()}",
        style=style,
    )
    if provider in ("cloudflare", "ai_horde"):
        await usage.increment_usage(db, provider)

    url = await storage.upload_bytes(
        img_bytes,
        f"projects/{project.id}/characters/{character.id}_ref.png",
        "image/png",
    )
    character.reference_image_url = url
    await db.commit()
    return url, provider


async def generate_single_panel_asset(
    db: AsyncSession,
    project: Project,
    panel: Panel,
    characters_by_id: Dict[str, Character],
) -> tuple[str, str]:
    """Generate raw art + composited bubble preview for a single panel with character refs."""
    panel.status = "generating"
    await db.commit()

    present_chars = [
        characters_by_id[cid]
        for cid in (panel.character_ids or [])
        if cid in characters_by_id
    ][:4]

    # Collect reference images (up to 4) for all characters present in this panel
    ref_images: List[bytes] = []
    ref_names: List[str] = []
    for ch in present_chars:
        if ch.reference_image_url:
            raw_ref = await storage.download_bytes(ch.reference_image_url)
            if raw_ref:
                ref_images.append(raw_ref)
                ref_names.append(ch.name)

    present_descs = [c.description or "" for c in present_chars if c.description]
    prompt = image_gen.build_panel_prompt(
        panel.description or "Comic book action scene",
        present_descs,
        panel.style or project.style or "graphic-novel",
        character_names=ref_names if ref_images else [c.name for c in present_chars],
        has_reference_images=bool(ref_images),
    )

    cf_used = await usage.get_daily_usage(db, "cloudflare")
    prefer_horde = cf_used >= settings.CF_DAILY_IMAGE_LIMIT

    img_bytes, provider = await image_gen.generate_image(
        prompt,
        width=1024,
        height=1024,
        steps=25,
        reference_images=ref_images or None,
        prefer_ai_horde=prefer_horde,
        label=f"PANEL {panel.panel_number}",
        style=panel.style or project.style or "graphic-novel",
    )

    if provider in ("cloudflare", "ai_horde"):
        await usage.increment_usage(db, provider)

    raw_url = await storage.upload_bytes(
        img_bytes, f"projects/{project.id}/panels/{panel.id}.png", "image/png"
    )
    comp_bytes = compositor.composite_panel_bytes(
        img_bytes,
        panel.bubble_positions or [],
        dialogue=panel.dialogue or "",
        narration=panel.narration or "",
        sfx=panel.sfx or "",
    )
    comp_url = await storage.upload_bytes(
        comp_bytes, f"projects/{project.id}/panels/{panel.id}_composited.png", "image/png"
    )

    panel.image_url = raw_url
    panel.composited_url = comp_url
    panel.status = "complete"
    await db.commit()
    return raw_url, provider


async def generate_cover_asset(db: AsyncSession, project: Project) -> Cover:
    """Generate cover artwork and composite masthead typography."""
    cover_res = await db.execute(select(Cover).where(Cover.project_id == project.id))
    cover = cover_res.scalar_one_or_none()
    if cover is None:
        cover = Cover(
            project_id=project.id,
            title=project.title,
            subtitle=f"A {project.genre or 'comic'} story",
            issue_label="ISSUE #1",
            credits="Created with ComicForge AI",
        )
        db.add(cover)
        await db.flush()

    char_res = await db.execute(
        select(Character).where(Character.project_id == project.id)
    )
    chars = char_res.scalars().all()
    main_char = next((c for c in chars if c.role == "protagonist"), chars[0] if chars else None)
    main_desc = main_char.description if main_char else ""
    ref_images = []
    if main_char and main_char.reference_image_url:
        raw_ref = await storage.download_bytes(main_char.reference_image_url)
        if raw_ref:
            ref_images.append(raw_ref)

    prompt = image_gen.build_cover_prompt(
        main_desc or "",
        project.genre or "adventure",
        project.style or "graphic-novel",
        cover.title or project.title,
    )
    cf_used = await usage.get_daily_usage(db, "cloudflare")
    img_bytes, provider = await image_gen.generate_image(
        prompt,
        width=1024,
        height=1536,
        steps=25,
        reference_images=ref_images or None,
        prefer_ai_horde=cf_used >= settings.CF_DAILY_IMAGE_LIMIT,
        label="COVER ART",
        style=project.style or "graphic-novel",
    )
    if provider in ("cloudflare", "ai_horde"):
        await usage.increment_usage(db, provider)

    raw_url = await storage.upload_bytes(
        img_bytes, f"projects/{project.id}/cover_raw.png", "image/png"
    )
    comp_bytes = compositor.composite_cover_bytes(
        img_bytes,
        title=cover.title or project.title,
        subtitle=cover.subtitle or "",
        issue_label=cover.issue_label or "ISSUE #1",
        credits=cover.credits or "Created with ComicForge AI",
    )
    comp_url = await storage.upload_bytes(
        comp_bytes, f"projects/{project.id}/cover.png", "image/png"
    )
    cover.image_url = raw_url
    cover.composited_url = comp_url
    await db.commit()
    await db.refresh(cover)
    return cover


async def run_full_generation_pipeline(project_id: str) -> None:
    """Full pipeline: Story -> Characters -> Panels -> Cover."""
    async with database.AsyncSessionLocal() as db:
        try:
            res = await db.execute(select(Project).where(Project.id == project_id))
            project = res.scalar_one_or_none()
            if not project:
                await emit_event(project_id, "error", {"message": "Project not found"})
                return

            project.status = "generating"
            await db.commit()
            await emit_event(project_id, "started", {"stage": "story", "progress": 5})

            # Stage 1: Story + Characters
            story_data, llm_provider = await llm.generate_story_json(
                project.story_prompt or project.title,
                genre=project.genre or "adventure",
                style=project.style or "graphic-novel",
                title=project.title,
            )
            if llm_provider in ("gemini", "groq"):
                await usage.increment_usage(db, llm_provider)

            await persist_story_to_db(db, project, story_data, replace_existing=True)
            await emit_event(
                project_id,
                "story_done",
                {"stage": "characters", "provider": llm_provider, "progress": 20},
            )

            # Stage 2: Generate 512x512 Character Reference Sheets BEFORE panels
            res = await db.execute(select(Project).where(Project.id == project_id))
            project = res.scalar_one()
            char_list = list(project.characters)
            total_chars = max(len(char_list), 1)
            for c_idx, character in enumerate(char_list, start=1):
                try:
                    await generate_character_reference_asset(db, project, character)
                    await emit_event(
                        project_id,
                        "character_ref_done",
                        {
                            "stage": "characters",
                            "character_id": character.id,
                            "character_name": character.name,
                            "progress": 20 + int((c_idx / total_chars) * 20),
                        },
                    )
                except Exception as exc:
                    logger.warning("Reference sheet failed for %s: %s", character.name, exc)

            await emit_event(project_id, "characters_done", {"stage": "panels", "progress": 40})

            # Stage 3: Panels (passing character reference images as input_image_0..3)
            res = await db.execute(select(Project).where(Project.id == project_id))
            project = res.scalar_one()
            chars_by_id = {c.id: c for c in project.characters}
            panels: List[Panel] = []
            for ch in project.chapters:
                panels.extend(ch.panels)

            total = max(len(panels), 1)
            for idx, panel in enumerate(panels, start=1):
                try:
                    url, provider = await generate_single_panel_asset(db, project, panel, chars_by_id)
                    pct = 35 + int((idx / total) * 50)
                    await emit_event(
                        project_id,
                        f"panel_{idx}_done",
                        {
                            "stage": "panels",
                            "panel_id": panel.id,
                            "panel_number": idx,
                            "total_panels": total,
                            "provider": provider,
                            "image_url": url,
                            "progress": pct,
                        },
                    )
                except Exception as exc:
                    logger.exception("Panel %s failed: %s", panel.id, exc)
                    panel.status = "failed"
                    await db.commit()

            # Stage 3: Cover
            await emit_event(project_id, "cover_started", {"stage": "cover", "progress": 90})
            await generate_cover_asset(db, project)

            project.status = "complete"
            await db.commit()
            await emit_event(project_id, "complete", {"stage": "complete", "progress": 100})
        except Exception as exc:
            logger.exception("Pipeline failed for %s: %s", project_id, exc)
            async with database.AsyncSessionLocal() as err_db:
                res = await err_db.execute(select(Project).where(Project.id == project_id))
                proj = res.scalar_one_or_none()
                if proj:
                    proj.status = "failed"
                    await err_db.commit()
            await emit_event(project_id, "error", {"message": str(exc)})
