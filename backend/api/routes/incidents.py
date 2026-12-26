"""CRUD routes for crisis incidents."""

import uuid

from fastapi import APIRouter, HTTPException, Query, status

from backend.schemas.common import DeleteResponse, IncidentStatus, SeverityLevel
from backend.schemas.incidents import IncidentCreate, IncidentResponse, IncidentUpdate
from database.connection import get_db, record_decision

router = APIRouter()


@router.get("/incidents", response_model=list[IncidentResponse], tags=["incidents"])
def list_incidents(
    sector_id: str | None = Query(default=None),
    severity: SeverityLevel | None = Query(default=None),
    incident_status: IncidentStatus | None = Query(default=None, alias="status"),
):
    clauses: list[str] = []
    params: list[str] = []
    if sector_id:
        clauses.append("sector_id = ?")
        params.append(sector_id)
    if severity:
        clauses.append("severity = ?")
        params.append(severity)
    if incident_status:
        clauses.append("status = ?")
        params.append(incident_status)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT * FROM incidents {where} ORDER BY priority_score DESC, updated_at DESC",
            params,
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/incidents/{incident_id}", response_model=IncidentResponse, tags=["incidents"])
def get_incident(incident_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
    return dict(row)


@router.post(
    "/incidents",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["incidents"],
)
def create_incident(payload: IncidentCreate):
    inc_id = payload.id or f"INC-{uuid.uuid4().hex[:6].upper()}"
    with get_db() as conn:
        if not conn.execute("SELECT id FROM sectors WHERE id = ?", (payload.sector_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Sector '{payload.sector_id}' not found.")
        conn.execute(
            """
            INSERT INTO incidents
                (id, title, sector_id, type, severity, status, affected, priority_score, assigned_team, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                inc_id,
                payload.title,
                payload.sector_id,
                payload.type,
                payload.severity,
                payload.status,
                payload.affected,
                payload.priority_score,
                payload.assigned_team,
                payload.summary,
            ),
        )
        record_decision(
            conn,
            actor="API",
            action=f"Logged incident {inc_id}: {payload.title}",
            entity_type="incident",
            entity_id=inc_id,
            sector_id=payload.sector_id,
            level="critical" if payload.severity == "critical" else "high" if payload.severity == "high" else "info",
        )
        row = conn.execute("SELECT * FROM incidents WHERE id = ?", (inc_id,)).fetchone()
    return dict(row)


@router.patch("/incidents/{incident_id}", response_model=IncidentResponse, tags=["incidents"])
def update_incident(incident_id: str, payload: IncidentUpdate):
    updates = payload.model_dump(exclude_unset=True)
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
        if "sector_id" in updates and not conn.execute(
            "SELECT id FROM sectors WHERE id = ?", (updates["sector_id"],)
        ).fetchone():
            raise HTTPException(
                status_code=404, detail=f"Sector '{updates['sector_id']}' not found."
            )
        if updates:
            set_clause = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(
                f"UPDATE incidents SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
                (*updates.values(), incident_id),
            )
            if "status" in updates and updates["status"] != existing["status"]:
                record_decision(
                    conn,
                    actor="EOC Operator",
                    action=f"Set {incident_id} status to {updates['status']}.",
                    entity_type="incident",
                    entity_id=incident_id,
                    sector_id=updates.get("sector_id", existing["sector_id"]),
                    level="ok" if updates["status"] == "resolved" else "info",
                )
        row = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
    return dict(row)


@router.delete("/incidents/{incident_id}", response_model=DeleteResponse, tags=["incidents"])
def delete_incident(incident_id: str):
    with get_db() as conn:
        if not conn.execute("SELECT id FROM incidents WHERE id = ?", (incident_id,)).fetchone():
            raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
        conn.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))
    return DeleteResponse(deleted=True, id=incident_id)
