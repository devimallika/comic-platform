"""Character Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class CharacterBase(BaseModel):
    name: str
    role: Optional[str] = "supporting"
    age: Optional[str] = None
    personality: Optional[str] = ""
    description: Optional[str] = ""


class CharacterCreate(CharacterBase):
    pass


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    age: Optional[str] = None
    personality: Optional[str] = None
    description: Optional[str] = None
    reference_image_url: Optional[str] = None


class CharacterOut(CharacterBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    reference_image_url: Optional[str] = None
    created_at: datetime
