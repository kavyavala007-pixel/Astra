"""Schemas for simulation scenarios and decision history."""

from typing import Any

from pydantic import BaseModel, Field

from backend.schemas.common import DecisionLevel, ScenarioStatus


class ScenarioCreate(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=140)
    description: str = Field(default="", max_length=1000)
    severity_multiplier: float = Field(default=1.0, gt=0, le=10.0)
    blocked_corridors: list[str] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict)
    status: ScenarioStatus = "draft"


class ScenarioUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=140)
    description: str | None = Field(default=None, max_length=1000)
    severity_multiplier: float | None = Field(default=None, gt=0, le=10.0)
    blocked_corridors: list[str] | None = None
    parameters: dict[str, Any] | None = None
    status: ScenarioStatus | None = None


class ScenarioResponse(BaseModel):
    id: str
    name: str
    description: str
    severity_multiplier: float
    blocked_corridors: list[str]
    parameters: dict[str, Any]
    status: ScenarioStatus
    created_at: str
    updated_at: str


class DecisionCreate(BaseModel):
    actor: str = Field(..., min_length=1, max_length=80)
    action: str = Field(..., min_length=2, max_length=400)
    entity_type: str = Field(..., min_length=2, max_length=60)
    entity_id: str = Field(..., min_length=1, max_length=60)
    sector_id: str | None = Field(default=None, max_length=32)
    level: DecisionLevel = "info"
    details: str = Field(default="", max_length=1000)


class DecisionResponse(BaseModel):
    id: str
    actor: str
    action: str
    entity_type: str
    entity_id: str
    sector_id: str | None
    level: DecisionLevel
    details: str
    created_at: str
