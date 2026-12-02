"""Pydantic v2 DTO schemas for Phase 6 Interview Preparation & Voice Interviewer."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    group_name: str
    sort_order: int
    description: str
    question_count: int = 0


class PersonaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    role_title: str
    default_style: str
    tone_guidance: str
    description: str
    disclaimer: str


class RubricOut(BaseModel):
    id: uuid.UUID
    category_slug: str
    dimensions: list[str]
    hidden_answer_key_notes: str | None = None
    is_hidden_during_assessment: bool


class QuestionSummaryOut(BaseModel):
    id: uuid.UUID
    slug: str
    category_slug: str
    topic: str
    question_type: str
    difficulty: str
    experience_level: str
    relevant_roles: list[str]
    prompt_md: str
    source_label: str
    is_assessment_only: bool
    version_number: int


class QuestionDetailOut(BaseModel):
    id: uuid.UUID
    slug: str
    category_slug: str
    topic: str
    question_type: str
    difficulty: str
    experience_level: str
    relevant_roles: list[str]
    prompt_md: str
    follow_up_prompts: list[str]
    expected_concepts: list[str]
    common_mistakes: list[str]
    educational_explanation: str
    example_answer: str
    rubrics: list[RubricOut] = Field(default_factory=list)
    rubrics_redacted: bool = False
    source_label: str
    is_assessment_only: bool
    version_number: int
    created_at: datetime


class QuestionListOut(BaseModel):
    items: list[QuestionSummaryOut]
    total: int
    limit: int
    offset: int


class CustomQuestionCreateRequest(BaseModel):
    category_slug: str = Field(default="technical", min_length=2, max_length=60)
    topic: str = Field(min_length=2, max_length=120)
    question_type: str = Field(default="technical", min_length=2, max_length=40)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    experience_level: str = Field(
        default="entry", pattern="^(intern|fresher|entry|mid|senior)$"
    )
    prompt_md: str = Field(min_length=12, max_length=4000)
    expected_concepts: list[str] = Field(default_factory=list, max_length=12)
    common_mistakes: list[str] = Field(default_factory=list, max_length=12)
    follow_up_prompts: list[str] = Field(default_factory=list, max_length=8)
    educational_explanation: str = Field(default="", max_length=4000)
    example_answer: str = Field(default="", max_length=4000)
    is_assessment_only: bool = False
