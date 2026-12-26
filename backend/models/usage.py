"""Daily API usage tracker for free-tier rate limits."""
from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import Date, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


def _uuid_str() -> str:
    return str(uuid.uuid4())


class ApiUsage(Base):
    __tablename__ = "api_usage"
    __table_args__ = (UniqueConstraint("provider", "usage_date", name="uq_provider_date"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    provider: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    usage_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
