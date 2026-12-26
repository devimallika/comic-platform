"""Panel Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BubblePosition(BaseModel):
    id: Optional[str] = None
    x: float = 0.08
    y: float = 0.06
    w: float = 0.45
    h: float = 0.18
    type: str = "speech"  # speech | caption | sfx
    text: Optional[str] = None
    tailX: Optional[float] = 0.35
    tailY: Optional[float] = 0.35


class PanelUpdate(BaseModel):
    description: Optional[str] = None
    dialogue: Optional[str] = None
    narration: Optional[str] = None
    sfx: Optional[str] = None
    style: Optional[str] = None
    character_ids: Optional[List[str]] = None
    bubble_positions: Optional[List[dict[str, Any]]] = None


class BubblesUpdate(BaseModel):
    bubble_positions: List[dict[str, Any]] = Field(default_factory=list)


class PanelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    chapter_id: str
    scene_number: int = 1
    panel_number: int = 1
    description: Optional[str] = ""
    dialogue: Optional[str] = ""
    narration: Optional[str] = ""
    sfx: Optional[str] = ""
    image_url: Optional[str] = None
    composited_url: Optional[str] = None
    bubble_positions: List[dict[str, Any]] = Field(default_factory=list)
    character_ids: List[str] = Field(default_factory=list)
    style: Optional[str] = "graphic-novel"
    status: str = "pending"
    created_at: datetime
