"""Project, Chapter, Cover, Story, and Export Pydantic schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from schemas.character import CharacterOut
from schemas.page import PageOut
from schemas.panel import PanelOut


class ChapterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    chapter_number: int
    title: str
    created_at: datetime
    panels: List[PanelOut] = Field(default_factory=list)


class CoverUpdate(BaseModel):
    title: Optional[str] = None
    subtitle: Optional[str] = None
    issue_label: Optional[str] = None
    credits: Optional[str] = None


class CoverOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    title: Optional[str] = ""
    subtitle: Optional[str] = ""
    issue_label: Optional[str] = "ISSUE #1"
    credits: Optional[str] = ""
    image_url: Optional[str] = None
    composited_url: Optional[str] = None
    created_at: datetime


class ProjectCreate(BaseModel):
    title: Optional[str] = None
    story_prompt: str
    genre: str = "adventure"
    style: str = "graphic-novel"


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    genre: Optional[str] = None
    style: Optional[str] = None
    story_prompt: Optional[str] = None
    status: Optional[str] = None


class ProjectSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    title: str
    genre: Optional[str] = "adventure"
    style: Optional[str] = "graphic-novel"
    story_prompt: Optional[str] = ""
    status: str = "draft"
    tone: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    cover: Optional[CoverOut] = None
    panel_count: int = 0
    character_count: int = 0


class ProjectDetailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: Optional[str] = None
    title: str
    genre: Optional[str] = "adventure"
    style: Optional[str] = "graphic-novel"
    story_prompt: Optional[str] = ""
    status: str = "draft"
    tone: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    characters: List[CharacterOut] = Field(default_factory=list)
    chapters: List[ChapterOut] = Field(default_factory=list)
    pages: List[PageOut] = Field(default_factory=list)
    cover: Optional[CoverOut] = None


class StoryReviseRequest(BaseModel):
    feedback: str


class ExportRequest(BaseModel):
    format: str = "pdf"  # pdf | png
