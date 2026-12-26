"""CRUD routes for simulation scenarios and decision history."""

import json
import uuid

from fastapi import APIRouter, HTTPException, Query, status

from backend.schemas.common import DeleteResponse
from backend.schemas.simulation import (
    DecisionCreate,
    DecisionResponse,
    ScenarioCreate,
    ScenarioResponse,
    ScenarioUpdate,
)
from database.connection import get_db, record_decision

router = APIRouter()


def _deserialize_scenario(row) -> dict:
    data = dict(row)
    data["blocked_corridors"] = json.loads(data.pop("blocked_corridors") or "[]")
    data["parameters"] = json.loads(data.pop("parameters_json") or "{}")
    return data


# --- Simulation Scenarios ---


@router.get("/scenarios", response_model=list[ScenarioResponse], tags=["scenarios"])
def list_scenarios():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM simulation_scenarios ORDER BY updated_at DESC"
        ).fetchall()
    return [_deserialize_scenario(r) for r in rows]


@router.get("/scenarios/{scenario_id}", response_model=ScenarioResponse, tags=["scenarios"])
def get_scenario(scenario_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM simulation_scenarios WHERE id = ?", (scenario_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
    return _deserialize_scenario(row)


@router.post(
    "/scenarios",
    response_model=ScenarioResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["scenarios"],
)
def create_scenario(payload: ScenarioCreate):
    sc_id = payload.id or f"SIM-{uuid.uuid4().hex[:6].upper()}"
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO simulation_scenarios
                (id, name, description, severity_multiplier, blocked_corridors, parameters_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sc_id,
                payload.name,
                payload.description,
                payload.severity_multiplier,
                json.dumps(payload.blocked_corridors),
                json.dumps(payload.parameters),
                payload.status,
            ),
        )
        record_decision(
            conn,
            actor="Simulation",
            action=f"Created scenario '{payload.name}' ({sc_id}).",
            entity_type="scenario",
            entity_id=sc_id,
            level="info",
        )
        row = conn.execute(
            "SELECT * FROM simulation_scenarios WHERE id = ?", (sc_id,)
        ).fetchone()
    return _deserialize_scenario(row)


@router.patch("/scenarios/{scenario_id}", response_model=ScenarioResponse, tags=["scenarios"])
def update_scenario(scenario_id: str, payload: ScenarioUpdate):
    raw = payload.model_dump(exclude_unset=True)
    db_updates: dict = {}
    for k, v in raw.items():
        if k == "blocked_corridors":
            db_updates["blocked_corridors"] = json.dumps(v)
        elif k == "parameters":
            db_updates["parameters_json"] = json.dumps(v)
        else:
            db_updates[k] = v

    with get_db() as conn:
        if not conn.execute(
            "SELECT id FROM simulation_scenarios WHERE id = ?", (scenario_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
        if db_updates:
            set_clause = ", ".join(f"{k} = ?" for k in db_updates)
            conn.execute(
                f"UPDATE simulation_scenarios SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
                (*db_updates.values(), scenario_id),
            )
        row = conn.execute(
            "SELECT * FROM simulation_scenarios WHERE id = ?", (scenario_id,)
        ).fetchone()
    return _deserialize_scenario(row)


@router.delete("/scenarios/{scenario_id}", response_model=DeleteResponse, tags=["scenarios"])
def delete_scenario(scenario_id: str):
    with get_db() as conn:
        if not conn.execute(
            "SELECT id FROM simulation_scenarios WHERE id = ?", (scenario_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail=f"Scenario '{scenario_id}' not found.")
        conn.execute("DELETE FROM simulation_scenarios WHERE id = ?", (scenario_id,))
    return DeleteResponse(deleted=True, id=scenario_id)


# --- Decision History ---


@router.get("/decisions", response_model=list[DecisionResponse], tags=["decisions"])
def list_decisions(
    entity_type: str | None = Query(default=None),
    sector_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
):
    clauses: list[str] = []
    params: list = []
    if entity_type:
        clauses.append("entity_type = ?")
        params.append(entity_type)
    if sector_id:
        clauses.append("sector_id = ?")
        params.append(sector_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT * FROM decision_history {where} ORDER BY created_at DESC, rowid DESC LIMIT ?",
            params,
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/decisions/{decision_id}", response_model=DecisionResponse, tags=["decisions"])
def get_decision(decision_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM decision_history WHERE id = ?", (decision_id,)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Decision '{decision_id}' not found.")
    return dict(row)


@router.post(
    "/decisions",
    response_model=DecisionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["decisions"],
)
def create_decision(payload: DecisionCreate):
    with get_db() as conn:
        row = record_decision(
            conn,
            actor=payload.actor,
            action=payload.action,
            entity_type=payload.entity_type,
            entity_id=payload.entity_id,
            sector_id=payload.sector_id,
            level=payload.level,
            details=payload.details,
        )
    return row


@router.delete("/decisions/{decision_id}", response_model=DeleteResponse, tags=["decisions"])
def delete_decision(decision_id: str):
    with get_db() as conn:
        if not conn.execute(
            "SELECT id FROM decision_history WHERE id = ?", (decision_id,)
        ).fetchone():
            raise HTTPException(status_code=404, detail=f"Decision '{decision_id}' not found.")
        conn.execute("DELETE FROM decision_history WHERE id = ?", (decision_id,))
    return DeleteResponse(deleted=True, id=decision_id)
