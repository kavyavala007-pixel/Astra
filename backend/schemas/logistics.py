"""Schemas for resource allocations and logistics deliveries."""

from pydantic import BaseModel, Field

from backend.schemas.common import AllocationStatus, DeliveryStatus


class AllocationCreate(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=32)
    resource_id: str = Field(..., min_length=2, max_length=32)
    sector_id: str = Field(..., min_length=2, max_length=32)
    incident_id: str | None = Field(default=None, max_length=32)
    quantity: int = Field(..., gt=0)
    status: AllocationStatus = "planned"
    allocated_by: str = Field(default="operator", min_length=1, max_length=80)
    notes: str = Field(default="", max_length=500)


class AllocationUpdate(BaseModel):
    quantity: int | None = Field(default=None, gt=0)
    status: AllocationStatus | None = None
    notes: str | None = Field(default=None, max_length=500)


class AllocationResponse(BaseModel):
    id: str
    resource_id: str
    sector_id: str
    incident_id: str | None
    quantity: int
    status: AllocationStatus
    allocated_by: str
    notes: str
    created_at: str
    updated_at: str


class DeliveryCreate(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=32)
    allocation_id: str = Field(..., min_length=2, max_length=32)
    vehicle_id: str = Field(..., min_length=2, max_length=60)
    origin_depot: str = Field(..., min_length=2, max_length=120)
    destination_sector_id: str = Field(..., min_length=2, max_length=32)
    status: DeliveryStatus = "scheduled"
    eta_minutes: int | None = Field(default=None, ge=0)
    notes: str = Field(default="", max_length=500)


class DeliveryUpdate(BaseModel):
    vehicle_id: str | None = Field(default=None, min_length=2, max_length=60)
    status: DeliveryStatus | None = None
    eta_minutes: int | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=500)


class DeliveryResponse(BaseModel):
    id: str
    allocation_id: str
    vehicle_id: str
    origin_depot: str
    destination_sector_id: str
    status: DeliveryStatus
    eta_minutes: int | None
    dispatched_at: str | None
    delivered_at: str | None
    notes: str
