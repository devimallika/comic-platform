"""ComicForge FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import get_db, init_db
from routers import (
    auth,
    characters,
    cover,
    export,
    pages,
    panels,
    projects,
    steps,
    story,
    voice,
)
from services import usage


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Comic Creation Platform (100% Free Tier Stack)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Local static file serving for generated comic art when Supabase Storage isn't configured
app.mount("/static", StaticFiles(directory=str(settings.storage_path)), name="static")

# Include routers
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(story.router)
app.include_router(characters.router)
app.include_router(panels.router)
app.include_router(pages.router)
app.include_router(cover.router)
app.include_router(export.router)
app.include_router(steps.router)
app.include_router(voice.router)


@app.get("/", tags=["health"])
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "ok",
        "providers": {
            "llm": "gemini" if settings.has_gemini else ("groq" if settings.has_groq else "demo"),
            "image": "cloudflare" if settings.has_cloudflare else "demo",
            "storage": "supabase" if settings.has_supabase else "local",
        },
    }


@app.get("/health", tags=["health"])
async def health(db: AsyncSession = Depends(get_db)):
    cf_used = await usage.get_daily_usage(db, "cloudflare")
    return {
        "status": "healthy",
        "cloudflare_images_today": cf_used,
        "cloudflare_daily_limit": settings.CF_DAILY_IMAGE_LIMIT,
    }
