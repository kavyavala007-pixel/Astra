"""Schemas for sectors, population estimates, and sector needs."""

from pydantic import BaseModel, Field

from backend.schemas.common import ConfidenceLevel, SeverityLevel


class SectorCreate(BaseModel):
    id: str = Field(..., min_length=2, max_length=32, examples=["SEC-N2"])
    name: str = Field(..., min_length=2, max_length=120)
    zone: str = Field(..., min_length=1, max_length=40)
    severity: SeverityLevel
    status: str = Field(..., min_length=2, max_length=120)
    x: float = Field(..., ge=0, le=100)
    y: float = Field(..., ge=0, le=100)
    radius: float = Field(default=12.0, gt=0, le=40)


class SectorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    zone: str | None = Field(default=None, min_length=1, max_length=40)
    severity: SeverityLevel | None = None
    status: str | None = Field(default=None, min_length=2, max_length=120)
    x: float | None = Field(default=None, ge=0, le=100)
    y: float | None = Field(default=None, ge=0, le=100)
    radius: float | None = Field(default=None, gt=0, le=40)


class SectorResponse(BaseModel):
    id: str
    name: str
    zone: str
    severity: SeverityLevel
    status: str
    x: float
    y: float
    radius: float
    updated_at: str


class PopulationEstimateCreate(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=32)
    sector_id: str = Field(..., min_length=2, max_length=32)
    total_population: int = Field(..., ge=0)
    displaced_estimate: int = Field(default=0, ge=0)
    vulnerable_estimate: int = Field(default=0, ge=0)
    confidence: ConfidenceLevel = "medium"
    source: str = Field(default="manual", min_length=1, max_length=80)


class PopulationEstimateUpdate(BaseModel):
    total_population: int | None = Field(default=None, ge=0)
    displaced_estimate: int | None = Field(default=None, ge=0)
    vulnerable_estimate: int | None = Field(default=None, ge=0)
    confidence: ConfidenceLevel | None = None
    source: str | None = Field(default=None, min_length=1, max_length=80)


class PopulationEstimateResponse(BaseModel):
    id: str
    sector_id: str
    total_population: int
    displaced_estimate: int
    vulnerable_estimate: int
    confidence: ConfidenceLevel
    source: str
    recorded_at: str


class SectorNeedCreate(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=32)
    sector_id: str = Field(..., min_length=2, max_length=32)
    resource_type: str = Field(..., min_length=2, max_length=120)
    quantity_needed: int = Field(..., ge=0)
    quantity_fulfilled: int = Field(default=0, ge=0)
    urgency: SeverityLevel = "high"
    unit: str = Field(..., min_length=1, max_length=40)


class SectorNeedUpdate(BaseModel):
    resource_type: str | None = Field(default=None, min_length=2, max_length=120)
    quantity_needed: int | None = Field(default=None, ge=0)
    quantity_fulfilled: int | None = Field(default=None, ge=0)
    urgency: SeverityLevel | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=40)


class SectorNeedResponse(BaseModel):
    id: str
    sector_id: str
    resource_type: str
    quantity_needed: int
    quantity_fulfilled: int
    urgency: SeverityLevel
    unit: str
    updated_at: str
