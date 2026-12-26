"""CRUD routes for resource inventory."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from backend.schemas.common import DeleteResponse
from backend.schemas.resources import ResourceCreate, ResourceResponse, ResourceUpdate
from database.connection import compute_resource_status, get_db

router = APIRouter()


@router.get("/resources", response_model=list[ResourceResponse], tags=["resources"])
def list_resources(category: str | None = Query(default=None)):
    with get_db() as conn:
        if category:
            rows = conn.execute(
                "SELECT * FROM resource_inventory WHERE category = ? ORDER BY name ASC",
                (category,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM resource_inventory ORDER BY name ASC").fetchall()
    return [dict(r) for r in rows]


@router.get("/resources/{resource_id}", response_model=ResourceResponse, tags=["resources"])
def get_resource(resource_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM resource_inventory WHERE id = ?", (resource_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Resource '{resource_id}' not found.")
    return dict(row)


@router.post(
    "/resources",
    response_model=ResourceResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["resources"],
)
def create_resource(payload: ResourceCreate):
    if payload.deployed > payload.total:
        raise HTTPException(
            status_code=400, detail="Deployed quantity cannot exceed total inventory."
        )
    res_id = payload.id or f"RES-{uuid.uuid4().hex[:6].upper()}"
    available = payload.total - payload.deployed
    res_status = compute_resource_status(payload.total, available)
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO resource_inventory
                (id, name, category, total, deployed, available, unit, depot, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                res_id,
                payload.name,
                payload.category,
                payload.total,
                payload.deployed,
                available,
                payload.unit,
                payload.depot,
                res_status,
            ),
        )
        row = conn.execute(
            "SELECT * FROM resource_inventory WHERE id = ?", (res_id,)
        ).fetchone()
    return dict(row)


@router.patch("/resources/{resource_id}", response_model=ResourceResponse, tags=["resources"])
def update_resource(resource_id: str, payload: ResourceUpdate):
    updates = payload.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM resource_inventory WHERE id = ?", (resource_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Resource '{resource_id}' not found.")

        total = updates.get("total", existing["total"])
        deployed = updates.get("deployed", existing["deployed"])
        if deployed > total:
            raise HTTPException(
                status_code=400, detail="Deployed quantity cannot exceed total inventory."
            )
        available = total - deployed
        updates["available"] = available
        updates["status"] = compute_resource_status(total, available)

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(
            f"UPDATE resource_inventory SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
            (*updates.values(), resource_id),
        )
        row = conn.execute(
            "SELECT * FROM resource_inventory WHERE id = ?", (resource_id,)
        ).fetchone()
    return dict(row)


@router.delete("/resources/{resource_id}", response_model=DeleteResponse, tags=["resources"])
def delete_resource(resource_id: str):
    with get_db() as conn:
        if not conn.execute(
            "SELECT id FROM resource_inventory WHERE id = ?", (resource_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail=f"Resource '{resource_id}' not found.")
        conn.execute("DELETE FROM resource_inventory WHERE id = ?", (resource_id,))
    return DeleteResponse(deleted=True, id=resource_id)
