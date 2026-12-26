"""CRUD routes for resource allocations and logistics deliveries."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from backend.schemas.common import DeleteResponse, DeliveryStatus
from backend.schemas.logistics import (
    AllocationCreate,
    AllocationResponse,
    AllocationUpdate,
    DeliveryCreate,
    DeliveryResponse,
    DeliveryUpdate,
)
from database.connection import compute_resource_status, get_db, record_decision

router = APIRouter()


def _make_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:6].upper()}"


def _adjust_inventory(conn, resource_id: str, delta_deployed: int) -> None:
    res = conn.execute(
        "SELECT total, deployed, available FROM resource_inventory WHERE id = ?",
        (resource_id,),
    ).fetchone()
    if not res:
        raise HTTPException(status_code=404, detail=f"Resource '{resource_id}' not found.")
    new_deployed = res["deployed"] + delta_deployed
    new_available = res["total"] - new_deployed
    if new_available < 0:
        raise HTTPException(
            status_code=409,
            detail=f"Insufficient inventory for '{resource_id}': {res['available']} available.",
        )
    if new_deployed < 0:
        new_deployed = 0
        new_available = res["total"]
    new_status = compute_resource_status(res["total"], new_available)
    conn.execute(
        """
        UPDATE resource_inventory
        SET deployed = ?, available = ?, status = ?, updated_at = datetime('now')
        WHERE id = ?
        """,
        (new_deployed, new_available, new_status, resource_id),
    )


# --- Allocations ---


@router.get("/allocations", response_model=list[AllocationResponse], tags=["allocations"])
def list_allocations(
    sector_id: str | None = Query(default=None),
    resource_id: str | None = Query(default=None),
):
    clauses: list[str] = []
    params: list[str] = []
    if sector_id:
        clauses.append("sector_id = ?")
        params.append(sector_id)
    if resource_id:
        clauses.append("resource_id = ?")
        params.append(resource_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT * FROM allocations {where} ORDER BY created_at DESC", params
        ).fetchall()
    return [dict(r) for r in rows]


@router.get(
    "/allocations/{allocation_id}",
    response_model=AllocationResponse,
    tags=["allocations"],
)
def get_allocation(allocation_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM allocations WHERE id = ?", (allocation_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Allocation '{allocation_id}' not found.")
    return dict(row)


@router.post(
    "/allocations",
    response_model=AllocationResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["allocations"],
)
def create_allocation(payload: AllocationCreate):
    alloc_id = payload.id or _make_id("ALL")
    with get_db() as conn:
        if not conn.execute("SELECT id FROM sectors WHERE id = ?", (payload.sector_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Sector '{payload.sector_id}' not found.")
        if payload.incident_id and not conn.execute(
            "SELECT id FROM incidents WHERE id = ?", (payload.incident_id,)
        ).fetchone():
            raise HTTPException(
                status_code=404, detail=f"Incident '{payload.incident_id}' not found."
            )

        if payload.status != "cancelled":
            _adjust_inventory(conn, payload.resource_id, payload.quantity)

        conn.execute(
            """
            INSERT INTO allocations
                (id, resource_id, sector_id, incident_id, quantity, status, allocated_by, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                alloc_id,
                payload.resource_id,
                payload.sector_id,
                payload.incident_id,
                payload.quantity,
                payload.status,
                payload.allocated_by,
                payload.notes,
            ),
        )
        record_decision(
            conn,
            actor=payload.allocated_by,
            action=f"Allocated {payload.quantity} of {payload.resource_id} to {payload.sector_id}.",
            entity_type="allocation",
            entity_id=alloc_id,
            sector_id=payload.sector_id,
            level="info",
        )
        row = conn.execute("SELECT * FROM allocations WHERE id = ?", (alloc_id,)).fetchone()
    return dict(row)


@router.patch(
    "/allocations/{allocation_id}",
    response_model=AllocationResponse,
    tags=["allocations"],
)
def update_allocation(allocation_id: str, payload: AllocationUpdate):
    updates = payload.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM allocations WHERE id = ?", (allocation_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Allocation '{allocation_id}' not found.")

        old_qty = existing["quantity"] if existing["status"] != "cancelled" else 0
        new_status = updates.get("status", existing["status"])
        new_qty_raw = updates.get("quantity", existing["quantity"])
        new_qty = new_qty_raw if new_status != "cancelled" else 0
        delta = new_qty - old_qty
        if delta != 0:
            _adjust_inventory(conn, existing["resource_id"], delta)

        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE allocations SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
                (*updates.values(), allocation_id),
            )
            record_decision(
                conn,
                actor="EOC Operator",
                action=f"Updated allocation {allocation_id} (status: {new_status}, qty: {new_qty_raw}).",
                entity_type="allocation",
                entity_id=allocation_id,
                sector_id=existing["sector_id"],
                level="ok" if new_status == "delivered" else "info",
            )
        row = conn.execute(
            "SELECT * FROM allocations WHERE id = ?", (allocation_id,)
        ).fetchone()
    return dict(row)


@router.delete(
    "/allocations/{allocation_id}",
    response_model=DeleteResponse,
    tags=["allocations"],
)
def delete_allocation(allocation_id: str):
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM allocations WHERE id = ?", (allocation_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Allocation '{allocation_id}' not found.")
        if existing["status"] != "cancelled":
            _adjust_inventory(conn, existing["resource_id"], -existing["quantity"])
        conn.execute("DELETE FROM allocations WHERE id = ?", (allocation_id,))
    return DeleteResponse(deleted=True, id=allocation_id)


# --- Deliveries ---


@router.get("/deliveries", response_model=list[DeliveryResponse], tags=["deliveries"])
def list_deliveries(
    delivery_status: DeliveryStatus | None = Query(default=None, alias="status"),
    sector_id: str | None = Query(default=None),
):
    clauses: list[str] = []
    params: list[str] = []
    if delivery_status:
        clauses.append("status = ?")
        params.append(delivery_status)
    if sector_id:
        clauses.append("destination_sector_id = ?")
        params.append(sector_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_db() as conn:
        rows = conn.execute(f"SELECT * FROM deliveries {where} ORDER BY id DESC", params).fetchall()
    return [dict(r) for r in rows]


@router.get("/deliveries/{delivery_id}", response_model=DeliveryResponse, tags=["deliveries"])
def get_delivery(delivery_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM deliveries WHERE id = ?", (delivery_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Delivery '{delivery_id}' not found.")
    return dict(row)


@router.post(
    "/deliveries",
    response_model=DeliveryResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["deliveries"],
)
def create_delivery(payload: DeliveryCreate):
    del_id = payload.id or _make_id("DEL")
    with get_db() as conn:
        if not conn.execute(
            "SELECT id FROM allocations WHERE id = ?", (payload.allocation_id,)
        ).fetchone():
            raise HTTPException(
                status_code=404, detail=f"Allocation '{payload.allocation_id}' not found."
            )
        if not conn.execute(
            "SELECT id FROM sectors WHERE id = ?", (payload.destination_sector_id,)
        ).fetchone():
            raise HTTPException(
                status_code=404,
                detail=f"Sector '{payload.destination_sector_id}' not found.",
            )
        conn.execute(
            """
            INSERT INTO deliveries
                (id, allocation_id, vehicle_id, origin_depot, destination_sector_id, status, eta_minutes, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                del_id,
                payload.allocation_id,
                payload.vehicle_id,
                payload.origin_depot,
                payload.destination_sector_id,
                payload.status,
                payload.eta_minutes,
                payload.notes,
            ),
        )
        record_decision(
            conn,
            actor="Logistics",
            action=f"Scheduled delivery {del_id} ({payload.vehicle_id}) to {payload.destination_sector_id}.",
            entity_type="delivery",
            entity_id=del_id,
            sector_id=payload.destination_sector_id,
            level="info",
        )
        row = conn.execute("SELECT * FROM deliveries WHERE id = ?", (del_id,)).fetchone()
    return dict(row)


@router.patch("/deliveries/{delivery_id}", response_model=DeliveryResponse, tags=["deliveries"])
def update_delivery(delivery_id: str, payload: DeliveryUpdate):
    updates = payload.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute(
            "SELECT * FROM deliveries WHERE id = ?", (delivery_id,)
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Delivery '{delivery_id}' not found.")

        if updates:
            extra_sql = ""
            if updates.get("status") == "in_transit" and not existing["dispatched_at"]:
                extra_sql = ", dispatched_at = datetime('now')"
            elif updates.get("status") == "delivered" and not existing["delivered_at"]:
                extra_sql = ", delivered_at = datetime('now')"

            set_clause = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE deliveries SET {set_clause}{extra_sql} WHERE id = ?",
                (*updates.values(), delivery_id),
            )
            if "status" in updates and updates["status"] != existing["status"]:
                record_decision(
                    conn,
                    actor="Logistics",
                    action=f"Delivery {delivery_id} status changed to {updates['status']}.",
                    entity_type="delivery",
                    entity_id=delivery_id,
                    sector_id=existing["destination_sector_id"],
                    level="ok" if updates["status"] == "delivered" else "high" if updates["status"] == "delayed" else "info",
                )
        row = conn.execute("SELECT * FROM deliveries WHERE id = ?", (delivery_id,)).fetchone()
    return dict(row)


@router.delete("/deliveries/{delivery_id}", response_model=DeleteResponse, tags=["deliveries"])
def delete_delivery(delivery_id: str):
    with get_db() as conn:
        if not conn.execute("SELECT id FROM deliveries WHERE id = ?", (delivery_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Delivery '{delivery_id}' not found.")
        conn.execute("DELETE FROM deliveries WHERE id = ?", (delivery_id,))
    return DeleteResponse(deleted=True, id=delivery_id)
