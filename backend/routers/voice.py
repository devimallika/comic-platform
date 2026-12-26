"""Voice memo transcription router using Groq Whisper (whisper-large-v3-turbo)."""
from __future__ import annotations

import httpx
from fastapi import APIRouter, File, HTTPException, UploadFile

from config import settings

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """
    Upload an audio file (mp3, wav, m4a, webm) -> returns transcribed text.
    Uses Groq Whisper (free tier: 2,000 req/day, 25MB max).
    """
    if not settings.has_groq:
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY is not configured for voice transcription.",
        )

    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")
    if len(audio_bytes) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio file exceeds 25MB limit.")

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
            files={
                "file": (
                    file.filename or "audio.webm",
                    audio_bytes,
                    file.content_type or "audio/webm",
                )
            },
            data={"model": "whisper-large-v3-turbo"},
        )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"Groq Whisper error ({resp.status_code}): {resp.text[:250]}",
            )
        return {"text": resp.json().get("text", "")}
