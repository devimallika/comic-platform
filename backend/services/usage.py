"""Daily API usage tracker for free-tier rate limits."""
from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.usage import ApiUsage


async def get_daily_usage(db: AsyncSession, provider: str) -> int:
    today = date.today()
    result = await db.execute(
        select(ApiUsage).where(ApiUsage.provider == provider, ApiUsage.usage_date == today)
    )
    row = result.scalar_one_or_none()
    return row.count if row else 0


async def increment_usage(db: AsyncSession, provider: str, amount: int = 1) -> int:
    today = date.today()
    result = await db.execute(
        select(ApiUsage).where(ApiUsage.provider == provider, ApiUsage.usage_date == today)
    )
    row = result.scalar_one_or_none()
    if row is None:
        row = ApiUsage(provider=provider, usage_date=today, count=amount)
        db.add(row)
    else:
        row.count += amount
    await db.commit()
    return row.count
