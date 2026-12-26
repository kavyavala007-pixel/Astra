"""CRUD routes for sectors, population estimates, and sector needs."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from backend.schemas.common import DeleteResponse
from backend.schemas.sectors import (
    PopulationEstimateCreate,
    PopulationEstimateResponse,
    PopulationEstimateUpdate,
    SectorCreate,
    SectorNeedCreate,
    SectorNeedResponse,
    SectorNeedUpdate,
    SectorResponse,
    SectorUpdate,
)
from database.connection import get_db

router = APIRouter()


def _make_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:6].upper()}"


# --- Sectors ---


@router.get("/sectors", response_model=list[SectorResponse], tags=["sectors"])
def list_sectors():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM sectors ORDER BY id ASC").fetchall()
    return [dict(r) for r in rows]


@router.get("/sectors/{sector_id}", response_model=SectorResponse, tags=["sectors"])
def get_sector(sector_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM sectors WHERE id = ?", (sector_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Sector '{sector_id}' not found.")
    return dict(row)


@router.post(
    "/sectors",
    response_model=SectorResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["sectors"],
)
def create_sector(payload: SectorCreate):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM sectors WHERE id = ?", (payload.id,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Sector '{payload.id}' already exists.")
        conn.execute(
            """
            INSERT INTO sectors (id, name, zone, severity, status, x, y, radius)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.id,
                payload.name,
                payload.zone,
                payload.severity,
                payload.status,
                payload.x,
                payload.y,
                payload.radius,
            ),
        )
        row = conn.execute("SELECT * FROM sectors WHERE id = ?", (payload.id,)).fetchone()
    return dict(row)


@router.patch("/sectors/{sector_id}", response_model=SectorResponse, tags=["sectors"])
def update_sector(sector_id: str, payload: SectorUpdate):
    updates = payload.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM sectors WHERE id = ?", (sector_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Sector '{sector_id}' not found.")
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE sectors SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
                (*updates.values(), sector_id),
            )
        row = conn.execute("SELECT * FROM sectors WHERE id = ?", (sector_id,)).fetchone()
    return dict(row)


@router.delete("/sectors/{sector_id}", response_model=DeleteResponse, tags=["sectors"])
def delete_sector(sector_id: str):
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM sectors WHERE id = ?", (sector_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Sector '{sector_id}' not found.")
        conn.execute("DELETE FROM sectors WHERE id = ?", (sector_id,))
    return DeleteResponse(deleted=True, id=sector_id)


# --- Population Estimates ---


@router.get(
    "/population-estimates",
    response_model=list[PopulationEstimateResponse],
    tags=["population-estimates"],
)
def list_population_estimates(sector_id: str | None = Query(default=None)):
    with get_db() as conn:
        if sector_id:
            rows = conn.execute(
                "SELECT * FROM population_estimates WHERE sector_id = ? ORDER BY recorded_at DESC",
                (sector_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM population_estimates ORDER BY recorded_at DESC"
            ).fetchall()
    return [dict(r) for r in rows]


@router.get(
    "/population-estimates/{estimate_id}",
    response_model=PopulationEstimateResponse,
    tags=["population-estimates"],
)
def get_population_estimate(estimate_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM population_estimates WHERE id = ?", (estimate_id,)
        ).fetchone()
    if not row:
        raise HTTPException(
            status_code=404, detail=f"Population estimate '{estimate_id}' not found."
        )
    return dict(row)


@router.post(
    "/population-estimates",
    response_model=PopulationEstimateResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["population-estimates"],
)
def create_population_estimate(payload: PopulationEstimateCreate):
    est_id = payload.id or _make_id("POP")
    with get_db() as conn:
        if not conn.execute("SELECT id FROM sectors WHERE id = ?", (payload.sector_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Sector '{payload.sector_id}' not found.")
        conn.execute(
            """
            INSERT INTO population_estimates
                (id, sector_id, total_population, displaced_estimate, vulnerable_estimate, confidence, source)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                est_id,
                payload.sector_id,
                payload.total_population,
                payload.displaced_estimate,
                payload.vulnerable_estimate,
                payload.confidence,
                payload.source,
            ),
        )
        row = conn.execute(
            "SELECT * FROM population_estimates WHERE id = ?", (est_id,)
        ).fetchone()
    return dict(row)


@router.patch(
    "/population-estimates/{estimate_id}",
    response_model=PopulationEstimateResponse,
    tags=["population-estimates"],
)
def update_population_estimate(estimate_id: str, payload: PopulationEstimateUpdate):
    updates = payload.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM population_estimates WHERE id = ?", (estimate_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(
                status_code=404, detail=f"Population estimate '{estimate_id}' not found."
            )
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE population_estimates SET {set_clause}, recorded_at = datetime('now') WHERE id = ?",
                (*updates.values(), estimate_id),
            )
        row = conn.execute(
            "SELECT * FROM population_estimates WHERE id = ?", (estimate_id,)
        ).fetchone()
    return dict(row)


@router.delete(
    "/population-estimates/{estimate_id}",
    response_model=DeleteResponse,
    tags=["population-estimates"],
)
def delete_population_estimate(estimate_id: str):
    with get_db() as conn:
        if not conn.execute(
            "SELECT id FROM population_estimates WHERE id = ?", (estimate_id,)
        ).fetchone():
            raise HTTPException(
                status_code=404, detail=f"Population estimate '{estimate_id}' not found."
            )
        conn.execute("DELETE FROM population_estimates WHERE id = ?", (estimate_id,))
    return DeleteResponse(deleted=True, id=estimate_id)


# --- Sector Needs ---


@router.get("/sector-needs", response_model=list[SectorNeedResponse], tags=["sector-needs"])
def list_sector_needs(sector_id: str | None = Query(default=None)):
    with get_db() as conn:
        if sector_id:
            rows = conn.execute(
                "SELECT * FROM sector_needs WHERE sector_id = ? ORDER BY id ASC",
                (sector_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM sector_needs ORDER BY id ASC").fetchall()
    return [dict(r) for r in rows]


@router.get(
    "/sector-needs/{need_id}",
    response_model=SectorNeedResponse,
    tags=["sector-needs"],
)
def get_sector_need(need_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM sector_needs WHERE id = ?", (need_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Sector need '{need_id}' not found.")
    return dict(row)


@router.post(
    "/sector-needs",
    response_model=SectorNeedResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["sector-needs"],
)
def create_sector_need(payload: SectorNeedCreate):
    need_id = payload.id or _make_id("NEED")
    with get_db() as conn:
        if not conn.execute("SELECT id FROM sectors WHERE id = ?", (payload.sector_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Sector '{payload.sector_id}' not found.")
        conn.execute(
            """
            INSERT INTO sector_needs
                (id, sector_id, resource_type, quantity_needed, quantity_fulfilled, urgency, unit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                need_id,
                payload.sector_id,
                payload.resource_type,
                payload.quantity_needed,
                payload.quantity_fulfilled,
                payload.urgency,
                payload.unit,
            ),
        )
        row = conn.execute("SELECT * FROM sector_needs WHERE id = ?", (need_id,)).fetchone()
    return dict(row)


@router.patch(
    "/sector-needs/{need_id}",
    response_model=SectorNeedResponse,
    tags=["sector-needs"],
)
def update_sector_need(need_id: str, payload: SectorNeedUpdate):
    updates = payload.model_dump(exclude_unset=True)
    with get_db() as conn:
        if not conn.execute("SELECT id FROM sector_needs WHERE id = ?", (need_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Sector need '{need_id}' not found.")
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE sector_needs SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
                (*updates.values(), need_id),
            )
        row = conn.execute("SELECT * FROM sector_needs WHERE id = ?", (need_id,)).fetchone()
    return dict(row)


@router.delete(
    "/sector-needs/{need_id}",
    response_model=DeleteResponse,
    tags=["sector-needs"],
)
def delete_sector_need(need_id: str):
    with get_db() as conn:
        if not conn.execute("SELECT id FROM sector_needs WHERE id = ?", (need_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Sector need '{need_id}' not found.")
        conn.execute("DELETE FROM sector_needs WHERE id = ?", (need_id,))
    return DeleteResponse(deleted=True, id=need_id)
