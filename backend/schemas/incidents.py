"""Schemas for crisis incidents."""

from pydantic import BaseModel, Field

from backend.schemas.common import IncidentStatus, SeverityLevel


class IncidentCreate(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=32)
    title: str = Field(..., min_length=3, max_length=160)
    sector_id: str = Field(..., min_length=2, max_length=32)
    type: str = Field(..., min_length=2, max_length=60)
    severity: SeverityLevel
    status: IncidentStatus = "active"
    affected: int = Field(default=0, ge=0)
    priority_score: float = Field(default=50.0, ge=0, le=100)
    assigned_team: str = Field(default="Unassigned", min_length=1, max_length=80)
    summary: str = Field(default="", max_length=1000)


class IncidentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    sector_id: str | None = Field(default=None, min_length=2, max_length=32)
    type: str | None = Field(default=None, min_length=2, max_length=60)
    severity: SeverityLevel | None = None
    status: IncidentStatus | None = None
    affected: int | None = Field(default=None, ge=0)
    priority_score: float | None = Field(default=None, ge=0, le=100)
    assigned_team: str | None = Field(default=None, min_length=1, max_length=80)
    summary: str | None = Field(default=None, max_length=1000)


class IncidentResponse(BaseModel):
    id: str
    title: str
    sector_id: str
    type: str
    severity: SeverityLevel
    status: IncidentStatus
    affected: int
    priority_score: float
    assigned_team: str
    summary: str
    created_at: str
    updated_at: str
