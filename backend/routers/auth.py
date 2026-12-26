"""Supabase JWT verification with dev bypass fallback."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from jose import JWTError, jwt

from config import settings

router = APIRouter(prefix="/auth", tags=["auth"])


def get_current_user_id(authorization: Optional[str] = Header(default=None)) -> Optional[str]:
    """Extract user_id from Bearer JWT (Supabase) or return None in dev mode."""
    if not authorization:
        if settings.ALLOW_DEV_AUTH_BYPASS:
            return None
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        if settings.ALLOW_DEV_AUTH_BYPASS:
            return None
        raise HTTPException(status_code=401, detail="Invalid Authorization header")

    token = parts[1]
    try:
        # Supabase signs JWTs with project JWT secret (HS256)
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
        return payload.get("sub")
    except JWTError:
        if settings.ALLOW_DEV_AUTH_BYPASS:
            try:
                unverified = jwt.get_unverified_claims(token)
                return unverified.get("sub")
            except Exception:
                return None
        raise HTTPException(status_code=401, detail="Invalid or expired token")


@router.post("/verify")
async def verify_token(user_id: Optional[str] = Depends(get_current_user_id)):
    return {
        "authenticated": user_id is not None,
        "user_id": user_id,
        "dev_bypass": settings.ALLOW_DEV_AUTH_BYPASS,
    }
