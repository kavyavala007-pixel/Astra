"""Schemas for resource inventory."""

from pydantic import BaseModel, Field

from backend.schemas.common import ResourceStatus


class ResourceCreate(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=60)
    total: int = Field(..., ge=0)
    deployed: int = Field(default=0, ge=0)
    unit: str = Field(..., min_length=1, max_length=40)
    depot: str = Field(..., min_length=2, max_length=120)


class ResourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    total: int | None = Field(default=None, ge=0)
    deployed: int | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, min_length=1, max_length=40)
    depot: str | None = Field(default=None, min_length=2, max_length=120)


class ResourceResponse(BaseModel):
    id: str
    name: str
    category: str
    total: int
    deployed: int
    available: int
    unit: str
    depot: str
    status: ResourceStatus
    updated_at: str
