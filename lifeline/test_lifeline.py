"""Verification tests for LIFELINE: Crisis Command engine & FastAPI endpoints."""

from pathlib import Path
import sys

# Ensure lifeline/ is importable whether pytest runs from repo root or lifeline/
_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from fastapi.testclient import TestClient

from engine import (
    RESOURCES,
    analyze_breaking_point,
    create_initial_world,
    dijkstra_routes,
    optimize_allocation,
    step_hour,
    toggle_road_block,
)
from main import app


def test_never_exceed_depot_or_convoy_capacity():
    ws = create_initial_world(seed=42, fairness=0.35)
    for fairness in (0.0, 0.35, 0.7, 1.0):
        ws.fairness = fairness
        plan = optimize_allocation(ws)
        for r in RESOURCES:
            used = sum(plan["allocated"][sid][r] for sid in plan["allocated"])
            assert used <= ws.depot_stock[r], f"Allocated {used} > depot {ws.depot_stock[r]} for {r}"
        for cp in plan["convoys"]:
            assert cp["used"] <= cp["capacity"], f"Convoy {cp['id']} overloaded: {cp['used']} > {cp['capacity']}"


def test_never_route_through_blocked_road():
    ws = create_initial_world(seed=42)
    toggle_road_block(ws, "R1")
    toggle_road_block(ws, "R2")
    routes = dijkstra_routes(ws)
    for sid, info in routes.items():
        if info["reachable"]:
            assert "R1" not in info["roads"], f"{sid} routed through blocked R1"
            assert "R2" not in info["roads"], f"{sid} routed through blocked R2"
    for cp in ws.plan["convoys"]:
        assert "R1" not in cp["roads"]
        assert "R2" not in cp["roads"]


def test_replan_after_road_block():
    ws = create_initial_world(seed=42)
    # Force S1 primary direct road closed and verify engine replans away from R1
    assert ws.roads["R1"].manual_blocked is False
    toggle_road_block(ws, "R1")
    assert ws.roads["R1"].manual_blocked is True
    assert any("R1" in log["message"] for log in ws.logs)
    for cp in ws.plan["convoys"]:
        assert "R1" not in cp["roads"]


def test_handle_unreachable_sector():
    ws = create_initial_world(seed=42)
    # Isolate Colaba (S6): R6 (Bandra-Worli Sea Link) and R12 (Marine Drive)
    toggle_road_block(ws, "R6")
    toggle_road_block(ws, "R12")
    assert "S6" in ws.plan["unreachable"]
    assert ws.plan["explanations"]["S6"]["reachable"] is False
    assert sum(ws.plan["allocated"]["S6"].values()) == 0
    for cp in ws.plan["convoys"]:
        assert cp["assigned_sector"] != "S6"
    # Engine must still step cleanly with an unreachable sector
    state = step_hour(ws)
    assert state["hour"] == 1
    assert "S6" in state["unreachable"]


def test_mumbai_locations_and_no_empty_trucks():
    ws = create_initial_world(seed=42)
    names = {n.name for n in ws.nodes.values()}
    assert {"BKC Relief Hub", "Borivali", "Thane", "Andheri", "Ghatkopar", "Dadar", "Colaba"}.issubset(names)

    for _ in range(12):
        st = step_hour(ws)
        for cp in st["convoys"]:
            if cp["used"] == 0:
                assert cp["assigned_sector"] is None, f"Empty truck dispatched: {cp}"


def test_breaking_point_and_deterministic_seed():
    a = create_initial_world(seed=42)
    b = create_initial_world(seed=42)
    assert a.plan["allocated"] == b.plan["allocated"]
    assert a.threats[0].x == b.threats[0].x

    bp = analyze_breaking_point(a)
    assert bp["worst_road"] is not None
    assert len(bp["all_impacts"]) > 0
    assert bp["recommendation"]


def test_api_endpoints_end_to_end():
    client = TestClient(app)
    assert client.post("/api/reset").status_code == 200
    s = client.get("/api/state")
    assert s.status_code == 200
    data = s.json()
    assert len(data["sectors"]) == 6
    assert len(data["convoys"]) == 3

    # Step hour
    assert client.post("/api/step").json()["hour"] == 1

    # Spawn threat
    st = client.post("/api/threat/spawn").json()
    assert len(st["threats"]) >= 3

    # Fairness
    f = client.post("/api/fairness", json={"fairness": 0.9}).json()
    assert f["fairness"] == 0.9

    # Block road
    rd = client.post("/api/road/R3/toggle").json()
    r3 = next(r for r in rd["roads"] if r["id"] == "R3")
    assert r3["manual_blocked"] is True

    # Breaking point
    bp = client.get("/api/breaking-point")
    assert bp.status_code == 200
    assert bp.json()["worst_road"] is not None

    # Exportable dispatch brief
    rep = client.get("/api/report")
    assert rep.status_code == 200
    rep_json = rep.json()
    assert rep_json["report_type"] == "LIFELINE Dispatch Brief"
    assert "engine_vs_baseline_24h" in rep_json
    assert all("role" in c for c in rep_json["convoys"])

    # Commander vs Engine valid evaluation (uses live remaining depot stock)
    ev = client.post(
        "/api/commander/evaluate",
        json={"allocations": {"S1": {"medical": 10, "water": 15, "power": 10}}},
    )
    assert ev.status_code == 200
    assert "verdict" in ev.json()

    # Over-budget rejected with 400
    bad = client.post(
        "/api/commander/evaluate",
        json={"allocations": {"S1": {"medical": 999, "water": 0, "power": 0}}},
    )
    assert bad.status_code == 400

    # Reset back to clean state
    assert client.post("/api/reset").json()["hour"] == 0
