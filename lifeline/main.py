"""LIFELINE: Crisis Command — FastAPI Server & Static Asset Host.

Run with:
    pip install -r requirements.txt && uvicorn main:app
"""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Dict

# Ensure sibling engine.py is importable whether launched from lifeline/ or workspace root
_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from engine import (
    DEFAULT_SEED,
    RESOURCES,
    WorldState,
    analyze_breaking_point,
    build_operational_report,
    create_initial_world,
    serialize_state,
    set_fairness,
    simulate_24h,
    spawn_threat,
    step_hour,
    toggle_road_block,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="LIFELINE: Crisis Command", version="1.0.0")

# Single in-memory world state with deterministic fixed seed
STATE: WorldState = create_initial_world(seed=DEFAULT_SEED, fairness=0.35)


class FairnessRequest(BaseModel):
    fairness: float = Field(..., ge=0.0, le=1.0)


class CommanderAllocRequest(BaseModel):
    allocations: Dict[str, Dict[str, int]]


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/style.css")
def serve_css() -> FileResponse:
    return FileResponse(STATIC_DIR / "style.css", media_type="text/css")


@app.get("/app.js")
def serve_js() -> FileResponse:
    return FileResponse(STATIC_DIR / "app.js", media_type="application/javascript")


@app.get("/api/state")
def get_state() -> dict:
    return serialize_state(STATE)


@app.post("/api/step")
def post_step() -> dict:
    return step_hour(STATE)


@app.post("/api/threat/spawn")
def post_spawn_threat() -> dict:
    return spawn_threat(STATE)


@app.post("/api/road/{road_id}/toggle")
def post_toggle_road(road_id: str) -> dict:
    try:
        return toggle_road_block(STATE, road_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/fairness")
def post_fairness(payload: FairnessRequest) -> dict:
    return set_fairness(STATE, payload.fairness)


@app.post("/api/reset")
def post_reset() -> dict:
    global STATE
    STATE = create_initial_world(seed=DEFAULT_SEED, fairness=0.35)
    return serialize_state(STATE)


@app.get("/api/breaking-point")
def get_breaking_point() -> dict:
    return analyze_breaking_point(STATE)


@app.get("/api/report")
def get_report() -> dict:
    return build_operational_report(STATE)


@app.post("/api/commander/evaluate")
def post_commander_evaluate(payload: CommanderAllocRequest) -> dict:
    # Validate requested allocations against depot stock & total convoy capacity
    total_convoy_cap = sum(c.capacity for c in STATE.convoys)
    totals = {r: 0 for r in RESOURCES}
    clean: Dict[str, Dict[str, int]] = {}
    for sid, res_map in payload.allocations.items():
        if sid not in STATE.nodes or STATE.nodes[sid].is_depot:
            raise HTTPException(status_code=400, detail=f"Invalid sector '{sid}'")
        clean[sid] = {}
        for r in RESOURCES:
            qty = int(res_map.get(r, 0))
            if qty < 0:
                raise HTTPException(status_code=400, detail=f"Negative allocation for {sid}/{r}")
            clean[sid][r] = qty
            totals[r] += qty

    for r in RESOURCES:
        if totals[r] > STATE.depot_stock[r]:
            raise HTTPException(
                status_code=400,
                detail=f"Requested {totals[r]} {r} exceeds depot stock ({STATE.depot_stock[r]}).",
            )
    total_requested = sum(totals.values())
    if total_requested > total_convoy_cap:
        raise HTTPException(
            status_code=400,
            detail=f"Requested {total_requested} total units exceeds convoy capacity ({total_convoy_cap}).",
        )

    commander_sim = simulate_24h(STATE, alloc_override=clean, mode="custom")
    engine_sim = simulate_24h(STATE, mode="engine")
    baseline_sim = simulate_24h(STATE, mode="baseline")

    unmet_diff = round(commander_sim["total_unmet"] - engine_sim["total_unmet"], 1)
    verdict = (
        f"Engine beat your plan by {unmet_diff} fewer unmet units."
        if unmet_diff > 0
        else f"You beat the engine by {abs(unmet_diff)} fewer unmet units!"
        if unmet_diff < 0
        else "Exact tie with the engine!"
    )
    return {
        "commander": commander_sim,
        "engine": engine_sim,
        "baseline": baseline_sim,
        "unmet_diff": unmet_diff,
        "verdict": verdict,
        "depot_used": totals,
        "convoy_used": total_requested,
        "convoy_capacity": total_convoy_cap,
    }
