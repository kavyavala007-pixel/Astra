"""LIFELINE: Crisis Command — Autonomous Crisis Resource Allocation Engine.

Pure-Python simulation & optimization engine with:
- Deterministic seeded world state (1 depot, 6 sectors, road graph, 3 convoys, moving threats)
- Dijkstra safest-fastest routing (cost = travel_time + risk_penalty)
- Marginal-benefit greedy unit allocation with fairness slider (0..1)
- 24-hour projection for Engine vs Naive Equal-Split Baseline vs Commander Manual Plan
- Breaking Point single-road failure analyzer
- Real-data Why / Why Not counterfactual explanations
- Live Collapse Clocks (hours until run-out with vs without current plan)
"""

from __future__ import annotations

import copy
import heapq
import math
import random
from dataclasses import dataclass, field
from typing import Any

RESOURCES = ("medical", "water", "power")
RESOURCE_CRITICALITY = {"medical": 1.65, "water": 1.35, "power": 1.05}
RESOURCE_LABELS = {"medical": "Medical Kits", "water": "Water Packs", "power": "Power Cells"}
RESOURCE_UNITS = {"medical": "kits", "water": "L-pk", "power": "cells"}
CARGO_QUANTUM = 5  # allocate in 5-unit parcels for fast, crisp marginal-benefit decisions
HORIZON_HOURS = 24
DEFAULT_SEED = 42


def _point_to_segment_distance(
    px: float, py: float, x1: float, y1: float, x2: float, y2: float
) -> float:
    dx = x2 - x1
    dy = y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / len_sq))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


@dataclass
class Node:
    id: str
    name: str
    x: float
    y: float
    is_depot: bool = False
    population: int = 0
    injured: int = 0
    stock: dict[str, float] = field(default_factory=dict)
    use_per_hour: dict[str, float] = field(default_factory=dict)


@dataclass
class Road:
    id: str
    a: str
    b: str
    travel_time: float
    name: str
    manual_blocked: bool = False
    threat_blocked: bool = False
    risk: float = 0.0  # 0..100+ penalty added to travel_time

    @property
    def blocked(self) -> bool:
        return self.manual_blocked or self.threat_blocked

    @property
    def cost(self) -> float:
        if self.blocked:
            return float("inf")
        return self.travel_time + self.risk


@dataclass
class Convoy:
    id: str
    name: str
    capacity: int
    speed: float  # travel hours scaling
    color: str
    role: str = "Autonomous Ground Unit"
    assigned_sector: str | None = None
    route: list[str] = field(default_factory=list)
    cargo: dict[str, int] = field(default_factory=dict)
    eta_hours: float = 0.0
    trip_cost: float = 0.0


@dataclass
class ThreatZone:
    id: str
    name: str
    x: float
    y: float
    radius: float
    vx: float
    vy: float
    growth: float
    severity: float = 1.0  # 1.0 = risky, >= 1.5 = core blocks roads


@dataclass
class WorldState:
    seed: int = DEFAULT_SEED
    hour: int = 0
    fairness: float = 0.35
    depot_stock: dict[str, int] = field(default_factory=dict)
    nodes: dict[str, Node] = field(default_factory=dict)
    roads: dict[str, Road] = field(default_factory=dict)
    convoys: list[Convoy] = field(default_factory=list)
    threats: list[ThreatZone] = field(default_factory=list)
    logs: list[dict[str, Any]] = field(default_factory=list)
    plan: dict[str, Any] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)
    next_threat_idx: int = 3
    rng_state: Any = None


def create_initial_world(seed: int = DEFAULT_SEED, fairness: float = 0.35) -> WorldState:
    rng = random.Random(seed)
    nodes = {
        "DEPOT": Node(
            id="DEPOT",
            name="BKC Relief Hub",
            x=430,
            y=245,
            is_depot=True,
        ),
        "S1": Node(
            id="S1",
            name="Borivali",
            x=285,
            y=72,
            population=1400,
            injured=165,
            stock={"medical": 22.0, "water": 58.0, "power": 30.0},
            use_per_hour={"medical": 6.5, "water": 11.0, "power": 5.0},
        ),
        "S2": Node(
            id="S2",
            name="Thane",
            x=645,
            y=78,
            population=1120,
            injured=92,
            stock={"medical": 34.0, "water": 42.0, "power": 20.0},
            use_per_hour={"medical": 3.8, "water": 7.2, "power": 4.8},
        ),
        "S3": Node(
            id="S3",
            name="Andheri",
            x=215,
            y=188,
            population=1550,
            injured=185,
            stock={"medical": 18.0, "water": 64.0, "power": 38.0},
            use_per_hour={"medical": 6.2, "water": 9.8, "power": 4.6},
        ),
        "S4": Node(
            id="S4",
            name="Ghatkopar",
            x=655,
            y=235,
            population=1650,
            injured=108,
            stock={"medical": 46.0, "water": 42.0, "power": 36.0},
            use_per_hour={"medical": 4.6, "water": 12.2, "power": 6.0},
        ),
        "S5": Node(
            id="S5",
            name="Dadar",
            x=315,
            y=350,
            population=860,
            injured=150,
            stock={"medical": 12.0, "water": 48.0, "power": 15.0},
            use_per_hour={"medical": 6.8, "water": 5.6, "power": 4.5},
        ),
        "S6": Node(
            id="S6",
            name="Colaba",
            x=275,
            y=432,
            population=690,
            injured=48,
            stock={"medical": 42.0, "water": 32.0, "power": 28.0},
            use_per_hour={"medical": 2.4, "water": 6.0, "power": 3.4},
        ),
    }

    roads = {
        "R1": Road("R1", "DEPOT", "S1", 2.6, "Western Express Hwy"),
        "R2": Road("R2", "DEPOT", "S2", 2.3, "Eastern Express Hwy"),
        "R3": Road("R3", "DEPOT", "S3", 1.8, "BKC–Andheri Link"),
        "R4": Road("R4", "DEPOT", "S4", 1.7, "SCLR Corridor"),
        "R5": Road("R5", "DEPOT", "S5", 1.6, "Bandra–Dadar Bridge"),
        "R6": Road("R6", "DEPOT", "S6", 2.8, "Bandra–Worli Sea Link"),
        "R7": Road("R7", "S1", "S2", 2.2, "Ghodbunder Rd"),
        "R8": Road("R8", "S1", "S3", 1.7, "SV Road"),
        "R9": Road("R9", "S2", "S4", 2.1, "LBS Marg"),
        "R10": Road("R10", "S3", "S4", 2.3, "JVLR"),
        "R11": Road("R11", "S4", "S5", 2.2, "Sion–Chembur Rd"),
        "R12": Road("R12", "S5", "S6", 1.8, "Marine Drive"),
    }

    convoys = [
        Convoy("C1", "Garuda-1", capacity=75, speed=1.0, color="#4ade80", role="Heavy UGV"),
        Convoy("C2", "Seva-2", capacity=65, speed=1.1, color="#38bdf8", role="Med Rover"),
        Convoy("C3", "Vayu-3", capacity=55, speed=0.95, color="#fbbf24", role="Rapid Rig"),
    ]

    threats = [
        ThreatZone(
            id="T1",
            name="Mithi River Flood",
            x=325 + rng.uniform(-8, 8),
            y=210 + rng.uniform(-8, 8),
            radius=52,
            vx=6.0,
            vy=-2.5,
            growth=1.5,
            severity=1.15,
        ),
        ThreatZone(
            id="T2",
            name="Worli Sea Surge",
            x=515 + rng.uniform(-8, 8),
            y=305 + rng.uniform(-8, 8),
            radius=48,
            vx=-5.0,
            vy=5.0,
            growth=1.3,
            severity=1.22,
        ),
    ]

    # Deliberately scarce warehouse stock (< 24h demand across all 6 Mumbai areas)
    depot_stock = {
        "medical": 120,
        "water": 180,
        "power": 115,
    }

    ws = WorldState(
        seed=seed,
        hour=0,
        fairness=fairness,
        depot_stock=depot_stock,
        nodes=nodes,
        roads=roads,
        convoys=convoys,
        threats=threats,
        rng_state=rng.getstate(),
    )
    update_road_risks(ws)
    add_log(ws, "SYSTEM", "Mumbai Monsoon scenario loaded at BKC Relief Hub (fixed seed #42).")
    replan(ws, reason="Initial Mumbai plan")
    return ws


def add_log(ws: WorldState, tag: str, message: str, level: str = "info") -> None:
    ws.logs.insert(
        0,
        {
            "hour": ws.hour,
            "tag": tag,
            "level": level,
            "message": message,
        },
    )
    del ws.logs[40:]


def update_road_risks(ws: WorldState) -> list[str]:
    """Recompute threat risk & blockage for every road based on threat circles."""
    newly_blocked: list[str] = []
    for road in ws.roads.values():
        na = ws.nodes[road.a]
        nb = ws.nodes[road.b]
        total_risk = 0.0
        was_blocked = road.threat_blocked
        is_blocked = False
        for t in ws.threats:
            dist = _point_to_segment_distance(t.x, t.y, na.x, na.y, nb.x, nb.y)
            if dist <= t.radius:
                penetration = 1.0 - (dist / max(t.radius, 1.0))
                if penetration >= 0.72 and t.severity >= 1.2:
                    is_blocked = True
                total_risk += (1.8 + 4.5 * penetration) * t.severity
        road.risk = round(total_risk, 2)
        road.threat_blocked = is_blocked
        if is_blocked and not was_blocked:
            newly_blocked.append(road.id)
    return newly_blocked


def _build_adj(ws: WorldState, blocked_override: set[str] | None = None) -> dict[str, list[tuple[str, float, str]]]:
    adj: dict[str, list[tuple[str, float, str]]] = {nid: [] for nid in ws.nodes}
    for road in ws.roads.values():
        if road.blocked:
            continue
        if blocked_override and road.id in blocked_override:
            continue
        c = road.cost
        adj[road.a].append((road.b, c, road.id))
        adj[road.b].append((road.a, c, road.id))
    return adj


def dijkstra_routes(
    ws: WorldState,
    origin: str = "DEPOT",
    blocked_override: set[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Safest-fastest shortest paths from origin using Dijkstra (cost = travel_time + risk)."""
    adj = _build_adj(ws, blocked_override=blocked_override)
    dist: dict[str, float] = {nid: float("inf") for nid in ws.nodes}
    prev: dict[str, tuple[str | None, str | None]] = {nid: (None, None) for nid in ws.nodes}
    dist[origin] = 0.0
    pq: list[tuple[float, str]] = [(0.0, origin)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w, rid in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = (u, rid)
                heapq.heappush(pq, (nd, v))

    results: dict[str, dict[str, Any]] = {}
    for nid in ws.nodes:
        if nid == origin:
            continue
        if math.isinf(dist[nid]):
            results[nid] = {
                "reachable": False,
                "cost": float("inf"),
                "travel_time": float("inf"),
                "risk": 0.0,
                "path": [],
                "roads": [],
            }
            continue
        path: list[str] = []
        rids: list[str] = []
        cur: str | None = nid
        while cur is not None:
            path.append(cur)
            p_node, p_road = prev[cur]
            if p_road is not None:
                rids.append(p_road)
            cur = p_node
        path.reverse()
        rids.reverse()
        travel = sum(ws.roads[rid].travel_time for rid in rids)
        risk = sum(ws.roads[rid].risk for rid in rids)
        results[nid] = {
            "reachable": True,
            "cost": round(dist[nid], 2),
            "travel_time": round(travel, 2),
            "risk": round(risk, 2),
            "path": path,
            "roads": rids,
        }
    return results


def hours_until_empty(stock: float, use_per_hour: float) -> float:
    if use_per_hour <= 0:
        return 999.0
    return max(0.0, stock / use_per_hour)


def compute_priority(
    node: Node,
    resource: str,
    projected_stock: float,
    route_cost: float,
    fairness: float,
) -> float:
    """Priority = population affected * urgency * resource criticality / route cost,
    blended with fairness slider (0 = save most people, 1 = leave no sector behind).
    """
    if math.isinf(route_cost) or route_cost <= 0:
        return 0.0
    rate = node.use_per_hour[resource]
    h_left = hours_until_empty(projected_stock, rate)

    # Urgency grows sharply as hours-until-empty approaches 0
    urgency = 1.0 / ((h_left + 0.75) ** 1.15)
    crit = RESOURCE_CRITICALITY[resource]

    # Affected population weights injured higher for medical
    if resource == "medical":
        pop_factor = node.population * 0.45 + node.injured * 4.5
    else:
        pop_factor = node.population * 0.75 + node.injured * 1.2

    # Fairness blends utilitarian (population-weighted) with egalitarian (equal per-sector)
    equal_pop = 950.0
    blended_pop = (1.0 - fairness) * pop_factor + fairness * equal_pop

    # Extra leave-no-sector-behind boost when a sector is about to collapse
    starvation_boost = 1.0 + fairness * (4.0 if h_left < 2.0 else 2.2 if h_left < 4.5 else 0.5)

    return (blended_pop * urgency * crit * starvation_boost) / max(route_cost, 0.5)


def optimize_allocation(
    ws: WorldState,
    blocked_override: set[str] | None = None,
) -> dict[str, Any]:
    """Allocate depot cargo in small units to highest marginal benefit across the 3 convoys."""
    routes = dijkstra_routes(ws, blocked_override=blocked_override)
    sector_ids = [nid for nid, n in ws.nodes.items() if not n.is_depot]
    reachable_ids = [sid for sid in sector_ids if routes[sid]["reachable"]]
    unreachable_ids = [sid for sid in sector_ids if not routes[sid]["reachable"]]

    remaining_depot = {r: int(ws.depot_stock[r]) for r in RESOURCES}
    allocated: dict[str, dict[str, int]] = {
        sid: {r: 0 for r in RESOURCES} for sid in sector_ids
    }
    projected_stock: dict[str, dict[str, float]] = {
        sid: {r: float(ws.nodes[sid].stock[r]) for r in RESOURCES} for sid in sector_ids
    }
    denied_reasons: dict[str, list[str]] = {sid: [] for sid in sector_ids}
    decision_trace: list[dict[str, Any]] = []

    for sid in unreachable_ids:
        denied_reasons[sid].append("Unreachable — all corridors from Central Depot are blocked.")

    total_convoy_cap = sum(c.capacity for c in ws.convoys)
    remaining_cap = total_convoy_cap

    # Track per-sector first-unit priority for explainability
    peak_priority: dict[str, dict[str, float]] = {
        sid: {
            r: round(
                compute_priority(
                    ws.nodes[sid],
                    r,
                    projected_stock[sid][r],
                    routes[sid]["cost"],
                    ws.fairness,
                ),
                1,
            )
            if routes[sid]["reachable"]
            else 0.0
            for r in RESOURCES
        }
        for sid in sector_ids
    }

    # Greedy marginal-benefit unit allocation respecting BOTH depot stock & total convoy capacity
    # Also ensure every unit fits cleanly inside the 3 convoys via bin-packing below.
    while remaining_cap >= CARGO_QUANTUM and reachable_ids:
        best_score = -1.0
        best_pair: tuple[str, str] | None = None
        for sid in reachable_ids:
            rc = routes[sid]["cost"]
            for r in RESOURCES:
                if remaining_depot[r] < CARGO_QUANTUM:
                    continue
                score = compute_priority(
                    ws.nodes[sid], r, projected_stock[sid][r], rc, ws.fairness
                )
                if score > best_score:
                    best_score = score
                    best_pair = (sid, r)
        if best_pair is None or best_score <= 0:
            break
        sid, r = best_pair
        allocated[sid][r] += CARGO_QUANTUM
        remaining_depot[r] -= CARGO_QUANTUM
        remaining_cap -= CARGO_QUANTUM
        projected_stock[sid][r] += CARGO_QUANTUM
        decision_trace.append(
            {
                "sector": sid,
                "resource": r,
                "units": CARGO_QUANTUM,
                "score": round(best_score, 1),
            }
        )

    # Assign actual convoys (3 convoys, each carries cargo for its highest-priority sector
    # and respects its own strict capacity).
    convoy_plans: list[dict[str, Any]] = []
    # Sort reachable sectors by total allocated cargo descending
    ranked_sectors = sorted(
        reachable_ids,
        key=lambda sid: (sum(allocated[sid].values()), max(peak_priority[sid].values())),
        reverse=True,
    )

    # Re-pack allocated cargo strictly into the 3 convoys so convoy.capacity is NEVER exceeded,
    # and never send a half-empty convoy into a disaster zone if depot still has stock.
    packed_alloc: dict[str, dict[str, int]] = {
        sid: {r: 0 for r in RESOURCES} for sid in sector_ids
    }
    depot_left = {r: int(ws.depot_stock[r]) for r in RESOURCES}
    sorted_convoys = sorted(ws.convoys, key=lambda c: c.capacity, reverse=True)
    for idx, convoy in enumerate(sorted_convoys):
        if idx < len(ranked_sectors) and sum(allocated[ranked_sectors[idx]].values()) > 0:
            sid = ranked_sectors[idx]
            cap_left = convoy.capacity
            cargo = {r: 0 for r in RESOURCES}
            # First load the greedy-allocated parcels for this sector
            for r in sorted(RESOURCES, key=lambda res: peak_priority[sid][res], reverse=True):
                take = min(allocated[sid][r], cap_left, depot_left[r])
                cargo[r] += take
                packed_alloc[sid][r] += take
                depot_left[r] -= take
                cap_left -= take
            # Top off any remaining truck capacity using highest marginal benefit for this sector
            while cap_left >= CARGO_QUANTUM:
                best_r = None
                best_s = -1.0
                for r in RESOURCES:
                    if depot_left[r] < CARGO_QUANTUM:
                        continue
                    cur_stock = ws.nodes[sid].stock[r] + packed_alloc[sid][r]
                    sc = compute_priority(ws.nodes[sid], r, cur_stock, routes[sid]["cost"], ws.fairness)
                    if sc > best_s:
                        best_s = sc
                        best_r = r
                if best_r is None:
                    break
                cargo[best_r] += CARGO_QUANTUM
                packed_alloc[sid][best_r] += CARGO_QUANTUM
                depot_left[best_r] -= CARGO_QUANTUM
                cap_left -= CARGO_QUANTUM
            if sum(cargo.values()) == 0:
                convoy_plans.append(
                    {
                        "id": convoy.id,
                        "name": convoy.name,
                        "role": convoy.role,
                        "capacity": convoy.capacity,
                        "used": 0,
                        "color": convoy.color,
                        "assigned_sector": None,
                        "sector_name": "Standby",
                        "cargo": {r: 0 for r in RESOURCES},
                        "route": [],
                        "roads": [],
                        "cost": 0.0,
                        "eta_hours": 0.0,
                    }
                )
            else:
                route_info = routes[sid]
                convoy_plans.append(
                    {
                        "id": convoy.id,
                        "name": convoy.name,
                        "role": convoy.role,
                        "capacity": convoy.capacity,
                        "used": sum(cargo.values()),
                        "color": convoy.color,
                        "assigned_sector": sid,
                        "sector_name": ws.nodes[sid].name,
                        "cargo": cargo,
                        "route": route_info["path"],
                        "roads": route_info["roads"],
                        "cost": route_info["cost"],
                        "eta_hours": round(route_info["travel_time"] * convoy.speed * 0.5, 1),
                    }
                )
        else:
            convoy_plans.append(
                {
                    "id": convoy.id,
                    "name": convoy.name,
                    "role": convoy.role,
                    "capacity": convoy.capacity,
                    "used": 0,
                    "color": convoy.color,
                    "assigned_sector": None,
                    "sector_name": "Standby",
                    "cargo": {r: 0 for r in RESOURCES},
                    "route": [],
                    "roads": [],
                    "cost": 0.0,
                    "eta_hours": 0.0,
                }
            )

    # Calculate final remaining depot after strict convoy packing
    final_used = {
        r: sum(packed_alloc[sid][r] for sid in sector_ids) for r in RESOURCES
    }
    assert all(final_used[r] <= ws.depot_stock[r] for r in RESOURCES)
    for cp in convoy_plans:
        assert cp["used"] <= cp["capacity"]

    # Build WHY / WHY NOT counterfactual explanations from REAL numbers
    explanations: dict[str, dict[str, Any]] = {}
    served_sectors = {cp["assigned_sector"] for cp in convoy_plans if cp["assigned_sector"]}
    for sid in sector_ids:
        node = ws.nodes[sid]
        got = packed_alloc[sid]
        total_got = sum(got.values())
        route = routes[sid]
        without_clocks = {
            r: round(hours_until_empty(node.stock[r], node.use_per_hour[r]), 1)
            for r in RESOURCES
        }
        with_clocks = {
            r: round(hours_until_empty(node.stock[r] + got[r], node.use_per_hour[r]), 1)
            for r in RESOURCES
        }
        min_without = min(without_clocks.values())
        min_with = min(with_clocks.values())

        why_got: list[str] = []
        why_denied: list[str] = []
        who_loses: list[str] = []

        if not route["reachable"]:
            why_denied.append("No safe open path exists from Central Depot (all connecting roads blocked).")
        else:
            if total_got > 0:
                top_r = max(RESOURCES, key=lambda r: got[r])
                why_got.append(
                    f"Received {total_got} total units (lead: {got[top_r]} {RESOURCE_LABELS[top_r].lower()}) "
                    f"because its shortest safe route cost is {route['cost']} and earliest collapse was {min_without}h."
                )
                why_got.append(
                    f"Population {node.population:,} ({node.injured} injured) lifted its collapse clock "
                    f"from {min_without}h → {min_with}h."
                )
            else:
                if sid not in served_sectors:
                    why_denied.append(
                        f"All 3 convoys were assigned to higher-priority sectors first ({', '.join(sorted(served_sectors)) or 'none'})."
                    )
                else:
                    why_denied.append("Depot reserves for its most urgent resources were exhausted.")

            # Check each resource denied vs demand
            for r in RESOURCES:
                deficit_24h = max(0, round(node.use_per_hour[r] * 12 - (node.stock[r] + got[r])))
                if deficit_24h > 0 and got[r] < allocated[sid][r]:
                    why_denied.append(
                        f"{allocated[sid][r] - got[r]} units of {r} trimmed to fit convoy capacity."
                    )
                elif deficit_24h > 0 and got[r] == 0:
                    if ws.depot_stock[r] - final_used[r] < CARGO_QUANTUM:
                        why_denied.append(f"No spare {r} left in depot ({ws.depot_stock[r]} total).")
                    else:
                        why_denied.append(
                            f"Other sectors had higher marginal benefit per route-cost for {r}."
                        )

            # Counterfactual: who would lose if we shifted 15 units of medical/water here?
            losers = sorted(
                [o for o in served_sectors if o != sid and sum(packed_alloc[o].values()) > 0],
                key=lambda o: min(hours_until_empty(ws.nodes[o].stock[r], ws.nodes[o].use_per_hour[r]) for r in RESOURCES),
            )
            if losers:
                loser_id = losers[0]
                ln = ws.nodes[loser_id]
                loser_got = sum(packed_alloc[loser_id].values())
                lose_r = max(RESOURCES, key=lambda r: packed_alloc[loser_id][r])
                if packed_alloc[loser_id][lose_r] > 0:
                    before_h = hours_until_empty(
                        ln.stock[lose_r] + packed_alloc[loser_id][lose_r],
                        ln.use_per_hour[lose_r],
                    )
                    after_h = hours_until_empty(
                        ln.stock[lose_r] + max(0, packed_alloc[loser_id][lose_r] - 10),
                        ln.use_per_hour[lose_r],
                    )
                    who_loses.append(
                        f"Redirecting 10 {lose_r} units here would pull them from {ln.name} ({loser_id}), "
                        f"cutting its {lose_r} runway from {before_h:.1f}h → {after_h:.1f}h."
                    )
                else:
                    who_loses.append(
                        f"Adding cargo here would displace {ln.name} ({loser_id}, currently allocated {loser_got} units)."
                    )
            else:
                who_loses.append("No other active sector currently holds spare convoy cargo to trade.")

        explanations[sid] = {
            "sector_id": sid,
            "sector_name": node.name,
            "reachable": route["reachable"],
            "route_cost": route["cost"] if route["reachable"] else None,
            "travel_time": route["travel_time"] if route["reachable"] else None,
            "risk": route["risk"] if route["reachable"] else None,
            "allocated": got,
            "peak_priority": peak_priority[sid],
            "collapse_without_plan": without_clocks,
            "collapse_with_plan": with_clocks,
            "min_collapse_without": min_without,
            "min_collapse_with": min_with,
            "why_got": why_got,
            "why_denied": why_denied,
            "who_loses": who_loses,
        }

    # Baseline equal-split plan (naive: split depot stock evenly across all 6 sectors, capped by convoy capacity)
    baseline_alloc: dict[str, dict[str, int]] = {
        sid: {r: ws.depot_stock[r] // max(len(sector_ids), 1) for r in RESOURCES}
        for sid in sector_ids
    }

    return {
        "fairness": ws.fairness,
        "routes": routes,
        "allocated": packed_alloc,
        "used_depot": final_used,
        "baseline_alloc": baseline_alloc,
        "convoys": convoy_plans,
        "explanations": explanations,
        "unreachable": unreachable_ids,
        "trace_sample": decision_trace[:10],
    }


def replan(ws: WorldState, reason: str = "State changed") -> dict[str, Any]:
    plan = optimize_allocation(ws)
    ws.plan = plan
    # Sync convoy objects with plan
    plan_by_id = {cp["id"]: cp for cp in plan["convoys"]}
    for c in ws.convoys:
        cp = plan_by_id.get(c.id)
        if cp:
            c.assigned_sector = cp["assigned_sector"]
            c.route = cp["route"]
            c.cargo = cp["cargo"]
            c.eta_hours = cp["eta_hours"]
            c.trip_cost = cp["cost"]
    dispatched = [
        f"{cp['name']}→{cp['assigned_sector']}({cp['used']}u)"
        for cp in plan["convoys"]
        if cp["assigned_sector"]
    ]
    add_log(
        ws,
        "ENGINE",
        f"Replanned ({reason}). Dispatch: {', '.join(dispatched) if dispatched else 'none (all blocked/empty)'}.",
        level="ok" if dispatched else "critical",
    )
    if plan["unreachable"]:
        add_log(
            ws,
            "ALERT",
            f"Unreachable sector(s): {', '.join(plan['unreachable'])}. Rerouting impossible.",
            level="critical",
        )
    return plan


def simulate_24h(
    ws: WorldState,
    alloc_override: dict[str, dict[str, int]] | None = None,
    mode: str = "engine",
    blocked_override: set[str] | None = None,
    horizon: int = HORIZON_HOURS,
) -> dict[str, Any]:
    """Simulate 24 hours from the current state for:
    - mode="engine": uses engine optimal allocation (or alloc_override)
    - mode="baseline": naive equal-split allocation across all 6 sectors
    - mode="custom": uses commander's alloc_override strictly
    """
    routes = dijkstra_routes(ws, blocked_override=blocked_override)
    sector_ids = [nid for nid, n in ws.nodes.items() if not n.is_depot]
    stocks = {
        sid: {r: float(ws.nodes[sid].stock[r]) for r in RESOURCES} for sid in sector_ids
    }

    if alloc_override is not None:
        delivery = {
            sid: {r: int(alloc_override.get(sid, {}).get(r, 0)) for r in RESOURCES}
            for sid in sector_ids
        }
    elif mode == "baseline":
        # Naive equal split ignoring urgency, injuries, and route risks —
        # BUT obeying the exact same depot stock AND 3-convoy cargo capacity limit
        # so the comparison against the engine is physically fair.
        total_cap = sum(c.capacity for c in ws.convoys)
        n = max(len(sector_ids), 1)
        raw_split = {
            sid: {r: ws.depot_stock[r] // n for r in RESOURCES} for sid in sector_ids
        }
        raw_total = sum(sum(raw_split[sid].values()) for sid in sector_ids)
        if raw_total > total_cap and raw_total > 0:
            scale = total_cap / raw_total
            delivery = {
                sid: {r: int(math.floor(raw_split[sid][r] * scale)) for r in RESOURCES}
                for sid in sector_ids
            }
        else:
            delivery = raw_split
    else:
        opt = optimize_allocation(ws, blocked_override=blocked_override)
        delivery = opt["allocated"]

    # Determine arrival hour per sector (deliveries arrive when route is open)
    arrival_hour: dict[str, int | None] = {}
    for sid in sector_ids:
        if not routes[sid]["reachable"]:
            arrival_hour[sid] = None
        else:
            arrival_hour[sid] = max(1, min(6, int(round(routes[sid]["travel_time"] * 0.6))))

    series: list[dict[str, Any]] = []
    cumulative_unmet = 0.0
    total_sector_hours_critical = 0

    for h in range(1, horizon + 1):
        # Apply scheduled deliveries
        for sid in sector_ids:
            if arrival_hour[sid] == h:
                for r in RESOURCES:
                    stocks[sid][r] += delivery[sid][r]

        unmet_this_hour = 0.0
        critical_sectors = 0
        for sid in sector_ids:
            node = ws.nodes[sid]
            sector_crit = False
            for r in RESOURCES:
                use = node.use_per_hour[r]
                if stocks[sid][r] >= use:
                    stocks[sid][r] -= use
                else:
                    shortfall = use - stocks[sid][r]
                    unmet_this_hour += shortfall
                    stocks[sid][r] = 0.0
                    sector_crit = True
            if sector_crit:
                critical_sectors += 1
        cumulative_unmet += unmet_this_hour
        total_sector_hours_critical += critical_sectors
        series.append(
            {
                "hour": h,
                "unmet": round(unmet_this_hour, 1),
                "cumulative_unmet": round(cumulative_unmet, 1),
                "critical_sectors": critical_sectors,
            }
        )

    # Estimate people-hours protected vs unserved
    total_used_cargo = sum(sum(delivery[sid].values()) for sid in sector_ids)
    return {
        "mode": mode,
        "series": series,
        "total_unmet": round(cumulative_unmet, 1),
        "critical_sector_hours": total_sector_hours_critical,
        "final_critical_sectors": series[-1]["critical_sectors"] if series else 0,
        "total_allocated": total_used_cargo,
        "delivery": delivery,
    }


def step_hour(ws: WorldState) -> dict[str, Any]:
    """Advance simulation by 1 hour: move threats, deliver active convoys, consume stock, replan."""
    ws.hour += 1
    rng = random.Random()
    if ws.rng_state is not None:
        rng.setstate(ws.rng_state)

    # 1. Deliver cargo from current convoy plan (simulate fast 1-tick dispatch pulse)
    for cp in ws.plan.get("convoys", []):
        sid = cp.get("assigned_sector")
        if not sid or cp.get("used", 0) <= 0:
            continue
        node = ws.nodes[sid]
        for r in RESOURCES:
            qty = int(cp["cargo"].get(r, 0))
            if qty > 0 and ws.depot_stock[r] >= qty:
                ws.depot_stock[r] -= qty
                node.stock[r] += qty
        add_log(
            ws,
            "DELIVERY",
            f"{cp['name']} delivered {cp['used']} units to {node.name} ({sid}).",
            level="ok",
        )

    # 2. Small depot trickle resupply so demos stay lively across many ticks
    ws.depot_stock["medical"] += 15
    ws.depot_stock["water"] += 25
    ws.depot_stock["power"] += 15

    # 3. Consume hourly stock in every sector
    shortfalls: list[str] = []
    for nid, node in ws.nodes.items():
        if node.is_depot:
            continue
        for r in RESOURCES:
            use = node.use_per_hour[r]
            if node.stock[r] >= use:
                node.stock[r] = round(node.stock[r] - use, 1)
            else:
                node.stock[r] = 0.0
                shortfalls.append(f"{nid}:{r}")

    if shortfalls:
        add_log(
            ws,
            "SHORTAGE",
            f"Stock depleted this hour: {', '.join(shortfalls[:5])}.",
            level="critical",
        )

    # 4. Move and grow threat zones
    for t in ws.threats:
        t.x += t.vx + rng.uniform(-3.0, 3.0)
        t.y += t.vy + rng.uniform(-3.0, 3.0)
        t.radius = min(105.0, t.radius + t.growth)
        if t.x < 90 or t.x > 790:
            t.vx *= -1
            t.x = max(90.0, min(790.0, t.x))
        if t.y < 60 or t.y > 420:
            t.vy *= -1
            t.y = max(60.0, min(420.0, t.y))

    ws.rng_state = rng.getstate()

    newly_blocked = update_road_risks(ws)
    if newly_blocked:
        add_log(
            ws,
            "THREAT",
            f"Threat engulfed road(s): {', '.join(newly_blocked)}.",
            level="warn",
        )

    # 5. Replan for the new hour
    replan(ws, reason=f"Hour {ws.hour} update")

    # 6. Record history point
    crit_now = sum(
        1
        for nid, n in ws.nodes.items()
        if not n.is_depot
        and min(hours_until_empty(n.stock[r], n.use_per_hour[r]) for r in RESOURCES) < 2.5
    )
    ws.history.append(
        {
            "hour": ws.hour,
            "critical_sectors": crit_now,
            "shortfalls": len(shortfalls),
        }
    )
    return serialize_state(ws)


def spawn_threat(ws: WorldState) -> dict[str, Any]:
    rng = random.Random()
    if ws.rng_state is not None:
        rng.setstate(ws.rng_state)

    idx = ws.next_threat_idx
    ws.next_threat_idx += 1
    x = rng.uniform(190, 690)
    y = rng.uniform(100, 370)
    t = ThreatZone(
        id=f"T{idx}",
        name=f"Waterlogging Zone {idx}",
        x=round(x, 1),
        y=round(y, 1),
        radius=50.0,
        vx=round(rng.uniform(-7, 7), 1),
        vy=round(rng.uniform(-6, 6), 1),
        growth=1.6,
        severity=1.45,
    )
    ws.threats.append(t)
    ws.rng_state = rng.getstate()
    newly_blocked = update_road_risks(ws)
    add_log(
        ws,
        "THREAT",
        f"Spawned {t.name} at ({int(t.x)}, {int(t.y)})."
        + (f" Blocked: {', '.join(newly_blocked)}." if newly_blocked else " Nearby roads marked risky."),
        level="warn",
    )
    replan(ws, reason=f"New threat {t.id}")
    return serialize_state(ws)


def toggle_road_block(ws: WorldState, road_id: str) -> dict[str, Any]:
    if road_id not in ws.roads:
        raise KeyError(f"Unknown road '{road_id}'")
    road = ws.roads[road_id]
    road.manual_blocked = not road.manual_blocked
    state_txt = "BLOCKED" if road.manual_blocked else "REOPENED"
    add_log(ws, "ROAD", f"{road.name} ({road.id}) manually {state_txt}.", level="warn" if road.manual_blocked else "ok")
    replan(ws, reason=f"Road {road.id} {state_txt.lower()}")
    return serialize_state(ws)


def set_fairness(ws: WorldState, fairness: float) -> dict[str, Any]:
    ws.fairness = max(0.0, min(1.0, float(fairness)))
    add_log(ws, "POLICY", f"Fairness slider set to {ws.fairness:.2f}.", level="info")
    replan(ws, reason=f"Fairness → {ws.fairness:.2f}")
    return serialize_state(ws)


def analyze_breaking_point(ws: WorldState) -> dict[str, Any]:
    """Test blocking each open road one at a time and find the single road whose loss hurts most."""
    base_sim = simulate_24h(ws, mode="engine")
    base_routes = dijkstra_routes(ws)
    base_unmet = base_sim["total_unmet"]

    impacts: list[dict[str, Any]] = []
    for road in ws.roads.values():
        if road.blocked:
            continue
        sim = simulate_24h(ws, mode="engine", blocked_override={road.id})
        opt = optimize_allocation(ws, blocked_override={road.id})
        delta = round(sim["total_unmet"] - base_unmet, 1)
        crit_delta = sim["critical_sector_hours"] - base_sim["critical_sector_hours"]

        # Also measure total extra detour cost (hours + threat risk) across reachable sectors
        delay_delta = 0.0
        for sid, info in opt["routes"].items():
            if info["reachable"] and base_routes[sid]["reachable"]:
                delay_delta += max(0.0, info["cost"] - base_routes[sid]["cost"])
        delay_delta = round(delay_delta, 1)

        impacts.append(
            {
                "road_id": road.id,
                "road_name": road.name,
                "from": road.a,
                "to": road.b,
                "unmet_delta": delta,
                "total_unmet": sim["total_unmet"],
                "critical_sector_hours_delta": crit_delta,
                "delay_delta": delay_delta,
                "unreachable": opt["unreachable"],
            }
        )

    impacts.sort(
        key=lambda x: (
            len(x["unreachable"]),
            x["unmet_delta"],
            x["critical_sector_hours_delta"],
            x["delay_delta"],
        ),
        reverse=True,
    )
    worst = impacts[0] if impacts else None
    recommendation = "All roads are already closed."
    if worst:
        affected_nodes = [n for n in (worst["from"], worst["to"]) if not ws.nodes[n].is_depot]
        target_id = affected_nodes[0] if affected_nodes else worst["to"]
        tn = ws.nodes[target_id]
        urgent_r = min(RESOURCES, key=lambda r: hours_until_empty(tn.stock[r], tn.use_per_hour[r]))
        prepos_qty = int(math.ceil(tn.use_per_hour[urgent_r] * 4 / CARGO_QUANTUM) * CARGO_QUANTUM)
        if worst["unreachable"]:
            names = ", ".join(ws.nodes[s].name for s in worst["unreachable"])
            recommendation = (
                f"Closing {worst['road_name']} completely cuts off {names}. "
                f"Keep {prepos_qty} extra {urgent_r} units at {tn.name} before it fails."
            )
        elif worst["unmet_delta"] > 0:
            recommendation = (
                f"Closing {worst['road_name']} leaves {worst['unmet_delta']} more supplies missing over 24h. "
                f"Stock {prepos_qty} extra {urgent_r} units at {tn.name} in advance."
            )
        elif worst["delay_delta"] > 0:
            recommendation = (
                f"Closing {worst['road_name']} forces longer detours (+{worst['delay_delta']}h extra route cost/risk). "
                f"Consider stocking {prepos_qty} {urgent_r} units at {tn.name} early."
            )
        else:
            recommendation = (
                f"The road network currently has strong backups — closing {worst['road_name']} causes no major shortage. "
                f"Priority reserve: {prepos_qty} {urgent_r} units at {tn.name}."
            )

    return {
        "baseline_unmet": base_unmet,
        "worst_road": worst,
        "recommendation": recommendation,
        "all_impacts": impacts,
    }


def serialize_state(ws: WorldState) -> dict[str, Any]:
    engine_sim = simulate_24h(ws, mode="engine")
    baseline_sim = simulate_24h(ws, mode="baseline")

    sectors_out = []
    for nid, n in ws.nodes.items():
        if n.is_depot:
            continue
        exp = ws.plan["explanations"].get(nid, {})
        sectors_out.append(
            {
                "id": n.id,
                "name": n.name,
                "x": n.x,
                "y": n.y,
                "population": n.population,
                "injured": n.injured,
                "stock": {r: round(n.stock[r], 1) for r in RESOURCES},
                "use_per_hour": n.use_per_hour,
                "allocated": exp.get("allocated", {r: 0 for r in RESOURCES}),
                "priority_score": round(max((exp.get("peak_priority") or {"_none": 0.0}).values()), 1),
                "reachable": exp.get("reachable", True),
                "collapse_without_plan": exp.get("collapse_without_plan", {}),
                "collapse_with_plan": exp.get("collapse_with_plan", {}),
                "min_collapse_without": exp.get("min_collapse_without", 0.0),
                "min_collapse_with": exp.get("min_collapse_with", 0.0),
            }
        )

    depot = ws.nodes["DEPOT"]
    return {
        "seed": ws.seed,
        "hour": ws.hour,
        "fairness": ws.fairness,
        "depot": {
            "id": depot.id,
            "name": depot.name,
            "x": depot.x,
            "y": depot.y,
            "stock": dict(ws.depot_stock),
            "used": ws.plan.get("used_depot", {r: 0 for r in RESOURCES}),
        },
        "sectors": sectors_out,
        "roads": [
            {
                "id": r.id,
                "name": r.name,
                "a": r.a,
                "b": r.b,
                "travel_time": r.travel_time,
                "risk": r.risk,
                "cost": None if r.blocked else round(r.cost, 2),
                "blocked": r.blocked,
                "manual_blocked": r.manual_blocked,
                "threat_blocked": r.threat_blocked,
            }
            for r in ws.roads.values()
        ],
        "threats": [
            {
                "id": t.id,
                "name": t.name,
                "x": round(t.x, 1),
                "y": round(t.y, 1),
                "radius": round(t.radius, 1),
                "severity": t.severity,
            }
            for t in ws.threats
        ],
        "convoys": ws.plan.get("convoys", []),
        "explanations": ws.plan.get("explanations", {}),
        "logs": ws.logs[:25],
        "comparison": {
            "engine": engine_sim,
            "baseline": baseline_sim,
        },
        "unreachable": ws.plan.get("unreachable", []),
    }


def build_operational_report(ws: WorldState) -> dict[str, Any]:
    """Generate a downloadable JSON dispatch brief from live engine state."""
    state = serialize_state(ws)
    bp = analyze_breaking_point(ws)
    return {
        "report_type": "LIFELINE Dispatch Brief",
        "track": "TRK-04 — AI Crisis Intelligence & Master Strategy (PS #1)",
        "hour": state["hour"],
        "seed": state["seed"],
        "fairness": state["fairness"],
        "depot_stock": state["depot"]["stock"],
        "depot_allocated": state["depot"]["used"],
        "convoys": state["convoys"],
        "unreachable_sectors": state["unreachable"],
        "breaking_point": {
            "worst_road": bp["worst_road"],
            "recommendation": bp["recommendation"],
        },
        "engine_vs_baseline_24h": {
            "engine_unmet": state["comparison"]["engine"]["total_unmet"],
            "baseline_unmet": state["comparison"]["baseline"]["total_unmet"],
            "unmet_saved": round(
                state["comparison"]["baseline"]["total_unmet"]
                - state["comparison"]["engine"]["total_unmet"],
                1,
            ),
            "engine_critical_sector_hours": state["comparison"]["engine"]["critical_sector_hours"],
            "baseline_critical_sector_hours": state["comparison"]["baseline"]["critical_sector_hours"],
        },
        "sector_explanations": state["explanations"],
        "recent_log": state["logs"][:15],
    }
