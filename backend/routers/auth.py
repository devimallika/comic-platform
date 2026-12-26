"""Supabase JWT verification with optional dev bypass fallback."""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from jose import JWTError, jwt

from config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])

_supabase_admin = None


def _get_supabase_admin():
    global _supabase_admin
    if _supabase_admin is None and settings.has_supabase:
        try:
            from supabase import create_client

            _supabase_admin = create_client(
                settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY
            )
        except Exception as exc:
            logger.warning("Could not initialize Supabase admin client: %s", exc)
    return _supabase_admin


def get_current_user_id(
    authorization: Optional[str] = Header(default=None),
) -> Optional[str]:
    """
    Verify Bearer JWT via Supabase Auth API (primary) or HS256 secret fallback.
    When ALLOW_DEV_AUTH_BYPASS=true and no token is sent, returns None so local dev works smoothly.
    """
    if not authorization:
        if settings.ALLOW_DEV_AUTH_BYPASS:
            return None
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        if settings.ALLOW_DEV_AUTH_BYPASS:
            return None
        raise HTTPException(status_code=401, detail="Invalid Authorization header")

    token = parts[1].strip()
    if not token:
        if settings.ALLOW_DEV_AUTH_BYPASS:
            return None
        raise HTTPException(status_code=401, detail="Empty Bearer token")

    # 1. Primary: verify with Supabase Auth server
    sb = _get_supabase_admin()
    if sb is not None:
        try:
            user_resp = sb.auth.get_user(token)
            if user_resp and user_resp.user:
                return user_resp.user.id
        except Exception as exc:
            logger.debug("Supabase get_user failed: %s", exc)

    # 2. Fallback: local HS256 JWT verification
    try:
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
