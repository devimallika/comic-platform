"""Storage service: Supabase Storage with seamless local filesystem fallback."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import aiofiles
import httpx

from config import settings

logger = logging.getLogger(__name__)


def _local_file_path(object_path: str) -> Path:
    clean = object_path.lstrip("/").replace("..", "")
    dest = settings.storage_path / clean
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest


async def upload_bytes(
    data: bytes,
    object_path: str,
    content_type: str = "image/png",
) -> str:
    """
    Upload bytes to Supabase Storage if configured, otherwise save locally
    and serve via FastAPI /static/{object_path}.
    """
    clean_path = object_path.lstrip("/")

    if settings.has_supabase:
        try:
            url = (
                f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/"
                f"{settings.SUPABASE_STORAGE_BUCKET}/{clean_path}"
            )
            headers = {
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_KEY}",
                "apikey": settings.SUPABASE_SERVICE_KEY,
                "Content-Type": content_type,
                "x-upsert": "true",
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, content=data, headers=headers)
            if resp.status_code in (200, 201):
                return (
                    f"{settings.SUPABASE_URL.rstrip('/')}/storage/v1/object/public/"
                    f"{settings.SUPABASE_STORAGE_BUCKET}/{clean_path}"
                )
            logger.warning("Supabase upload failed (%s): %s", resp.status_code, resp.text[:200])
        except Exception as exc:
            logger.warning("Supabase upload exception, falling back to local: %s", exc)

    dest = _local_file_path(clean_path)
    async with aiofiles.open(dest, "wb") as f:
        await f.write(data)

    return f"{settings.BACKEND_PUBLIC_URL.rstrip('/')}/static/{clean_path}"


async def download_bytes(url: str) -> Optional[bytes]:
    """Read bytes from a local /static/ URL or fetch over HTTP."""
    if not url:
        return None

    prefix = f"{settings.BACKEND_PUBLIC_URL.rstrip('/')}/static/"
    if url.startswith(prefix):
        rel = url[len(prefix) :]
        path = _local_file_path(rel)
        if path.exists():
            async with aiofiles.open(path, "rb") as f:
                return await f.read()

    if url.startswith("/static/"):
        rel = url[len("/static/") :]
        path = _local_file_path(rel)
        if path.exists():
            async with aiofiles.open(path, "rb") as f:
                return await f.read()

    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                return resp.content
    except Exception as exc:
        logger.warning("Failed to download image %s: %s", url, exc)

    return None
