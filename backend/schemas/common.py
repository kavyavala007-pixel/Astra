"""Shared Pydantic types and common API response models."""

from typing import Literal

from pydantic import BaseModel

SeverityLevel = Literal["critical", "high", "moderate", "low"]
IncidentStatus = Literal["active", "monitoring", "resolved"]
ConfidenceLevel = Literal["low", "medium", "high"]
ResourceStatus = Literal["optimal", "watch", "constrained"]
AllocationStatus = Literal["planned", "dispatched", "delivered", "cancelled"]
DeliveryStatus = Literal["scheduled", "in_transit", "delayed", "delivered", "cancelled"]
ScenarioStatus = Literal["draft", "ready", "running", "completed"]
DecisionLevel = Literal["critical", "high", "info", "ok"]


class DeleteResponse(BaseModel):
    deleted: bool
    id: str
