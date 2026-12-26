"""Cover ORM model."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Cover(Base):
    __tablename__ = "covers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    title: Mapped[Optional[str]] = mapped_column(String(255), default="")
    subtitle: Mapped[Optional[str]] = mapped_column(String(255), default="")
    issue_label: Mapped[Optional[str]] = mapped_column(String(64), default="ISSUE #1")
    credits: Mapped[Optional[str]] = mapped_column(String(255), default="Created with ComicForge AI")
    image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    composited_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    project: Mapped["Project"] = relationship(back_populates="cover")
