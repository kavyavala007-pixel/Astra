"""System health and readiness endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter

from backend.config import APP_ENV, APP_NAME, APP_VERSION
from database.connection import check_db_health

router = APIRouter()

MODULES = [
    "data_ingestion",
    "priority_scoring",
    "forecasting",
    "optimization",
    "logistics",
    "simulation",
]


@router.get("/health")
def health_check() -> dict:
    db_ok = check_db_health()
    return {
        "service": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "unreachable",
        "modules": {name: "scaffolded" for name in MODULES},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
