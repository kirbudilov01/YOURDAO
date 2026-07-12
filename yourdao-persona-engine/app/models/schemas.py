from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


SourceType = Literal["telegram", "instagram", "youtube", "website", "file", "manual"]


class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    status: str


class SourceCreate(BaseModel):
    type: SourceType
    label: str = ""
    uri: str = ""
    text: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    profile_id: int
    type: str
    label: str
    uri: str
    status: str


class AnalyzeRequest(BaseModel):
    target_seconds: int = 100
    mode: Literal["fast", "deep"] = "fast"


class JobOut(BaseModel):
    id: int
    profile_id: int
    status: str
    progress: float
    stage: str
    result: dict[str, Any] = Field(default_factory=dict)
    error: str = ""


class OnboardingAnswerIn(BaseModel):
    question_key: str
    answer: str


class OnboardingBatch(BaseModel):
    answers: list[OnboardingAnswerIn]
