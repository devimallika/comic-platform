"""Panel ORM model."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Panel(Base):
    __tablename__ = "panels"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    chapter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scene_number: Mapped[int] = mapped_column(Integer, default=1)
    panel_number: Mapped[int] = mapped_column(Integer, default=1)
    description: Mapped[Optional[str]] = mapped_column(Text, default="")
    dialogue: Mapped[Optional[str]] = mapped_column(Text, default="")
    narration: Mapped[Optional[str]] = mapped_column(Text, default="")
    sfx: Mapped[Optional[str]] = mapped_column(String(120), default="")
    image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    composited_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bubble_positions: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list)
    character_ids: Mapped[List[str]] = mapped_column(JSON, default=list)
    style: Mapped[Optional[str]] = mapped_column(String(64), default="graphic-novel")
    status: Mapped[str] = mapped_column(String(32), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    chapter: Mapped["Chapter"] = relationship(back_populates="panels")
