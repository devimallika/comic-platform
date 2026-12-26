"""Page Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class PageCreate(BaseModel):
    page_number: Optional[int] = None
    layout: str = "2x2-grid"
    panel_ids: List[str] = Field(default_factory=list)
    layout_config: dict[str, Any] = Field(default_factory=dict)


class PageUpdate(BaseModel):
    page_number: Optional[int] = None
    layout: Optional[str] = None
    panel_ids: Optional[List[str]] = None
    layout_config: Optional[dict[str, Any]] = None


class PageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    page_number: int
    layout: str
    panel_ids: List[str] = Field(default_factory=list)
    layout_config: dict[str, Any] = Field(default_factory=dict)
    image_url: Optional[str] = None
    created_at: datetime
