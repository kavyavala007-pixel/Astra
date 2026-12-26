"""Idempotent seed data loader for CRISISIQ SQLite database."""

import json
from pathlib import Path

from database.connection import get_db


def seed_if_empty(db_path: Path | None = None) -> None:
    """Populate foundational sample records only when sectors table is empty."""
    with get_db(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM sectors").fetchone()[0]
        if count > 0:
            return

        conn.executemany(
            """
            INSERT INTO sectors (id, name, zone, severity, status, x, y, radius)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("SEC-N1", "North Harbor", "Zone A", "critical", "Flooding — Escalating", 24, 26, 14),
                ("SEC-E2", "Eastbridge Industrial", "Zone B", "high", "Power outage — Contained", 68, 30, 12),
                ("SEC-C3", "Central Civic Core", "Zone C", "moderate", "Shelter staging active", 47, 50, 13),
                ("SEC-W4", "Westgate Corridor", "Zone D", "high", "Roadblock — Rerouting", 20, 66, 11),
                ("SEC-S5", "Southshore Clinic", "Zone E", "low", "Monitoring", 64, 74, 10),
            ],
        )

        conn.executemany(
            """
            INSERT INTO population_estimates
                (id, sector_id, total_population, displaced_estimate, vulnerable_estimate, confidence, source)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("POP-001", "SEC-N1", 18400, 3200, 2900, "medium", "census_adjusted"),
                ("POP-002", "SEC-E2", 9200, 650, 1100, "high", "utility_telemetry"),
                ("POP-003", "SEC-C3", 31500, 840, 4200, "high", "shelter_registry"),
                ("POP-004", "SEC-W4", 14100, 1200, 2050, "medium", "field_estimate"),
                ("POP-005", "SEC-S5", 7800, 110, 1600, "high", "clinic_intake"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO incidents
                (id, title, sector_id, type, severity, status, affected, priority_score, assigned_team, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "INC-2041",
                    "Storm surge breach at Pier 7",
                    "SEC-N1",
                    "Flooding",
                    "critical",
                    "active",
                    6200,
                    94,
                    "Alpha Marine 2",
                    "Water level rose 1.4m above seawall threshold; two residential blocks require boat evacuation.",
                ),
                (
                    "INC-2040",
                    "Substation 4B transformer trip",
                    "SEC-E2",
                    "Power Outage",
                    "high",
                    "active",
                    4100,
                    81,
                    "Grid Ops 1",
                    "Backup generators active for cold-storage clinic; industrial feeder isolated pending inspection.",
                ),
                (
                    "INC-2039",
                    "Landslide obstructing West Arterial",
                    "SEC-W4",
                    "Access / Transit",
                    "high",
                    "active",
                    3800,
                    78,
                    "Civic Eng 3",
                    "Debris blocking both westbound lanes; medical convoys rerouted via South Highway.",
                ),
                (
                    "INC-2038",
                    "Elevated triage intake at Dockside Shelter",
                    "SEC-N1",
                    "Medical",
                    "critical",
                    "active",
                    950,
                    89,
                    "Med Team 4",
                    "Minor injury and hypothermia cases rising; requesting additional trauma kits and blankets.",
                ),
                (
                    "INC-2037",
                    "Overflow staging request at Civic Annex",
                    "SEC-C3",
                    "Shelter",
                    "moderate",
                    "monitoring",
                    1200,
                    56,
                    "Logistics 2",
                    "Capacity at 76%; pre-positioning 180 additional cots for incoming Harbor evacuees.",
                ),
                (
                    "INC-2036",
                    "Backup water pressure drop",
                    "SEC-W4",
                    "Utilities",
                    "moderate",
                    "monitoring",
                    2400,
                    52,
                    "Water Ops 2",
                    "Tanker dispatch scheduled; boil-water advisory issued for Sector W4 east blocks.",
                ),
                (
                    "INC-2035",
                    "Outpatient generator load check",
                    "SEC-S5",
                    "Power Outage",
                    "low",
                    "resolved",
                    420,
                    28,
                    "Grid Ops 2",
                    "Load balanced successfully; fuel reserves confirmed for 36 hours of continuous runtime.",
                ),
            ],
        )

        conn.executemany(
            """
            INSERT INTO sector_needs
                (id, sector_id, resource_type, quantity_needed, quantity_fulfilled, urgency, unit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("NEED-01", "SEC-N1", "Swift-Water Rescue Boats", 6, 4, "critical", "units"),
                ("NEED-02", "SEC-N1", "Medical Trauma Kits", 60, 42, "critical", "kits"),
                ("NEED-03", "SEC-E2", "Mobile Power Generators", 4, 3, "high", "units"),
                ("NEED-04", "SEC-W4", "Potable Water Pallets", 90, 50, "high", "pallets"),
                ("NEED-05", "SEC-C3", "Emergency Shelter Beds", 1020, 840, "moderate", "beds"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO resource_inventory
                (id, name, category, total, deployed, available, unit, depot, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("RES-MED", "Medical Trauma Kits", "Medical", 250, 108, 142, "kits", "Central Depot A", "optimal"),
                ("RES-BOAT", "Swift-Water Rescue Boats", "Search & Rescue", 12, 10, 2, "units", "Harbor Staging", "constrained"),
                ("RES-WATER", "Potable Water Pallets", "Supply", 400, 210, 190, "pallets", "Central Depot B", "watch"),
                ("RES-PWR", "Mobile Power Generators", "Infrastructure", 20, 15, 5, "units", "Eastbridge Yard", "constrained"),
                ("RES-BED", "Emergency Shelter Beds", "Shelter", 1200, 840, 360, "beds", "Civic Core Annex", "watch"),
                ("RES-COM", "Field Comms Relays", "Communications", 16, 7, 9, "nodes", "Mobile Command", "optimal"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO allocations
                (id, resource_id, sector_id, incident_id, quantity, status, allocated_by, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("ALL-101", "RES-BOAT", "SEC-N1", "INC-2041", 4, "dispatched", "dispatch_core", "Pier 7 evacuation surge"),
                ("ALL-102", "RES-MED", "SEC-N1", "INC-2038", 42, "delivered", "med_coord", "Dockside triage intake"),
                ("ALL-103", "RES-PWR", "SEC-E2", "INC-2040", 3, "delivered", "grid_ops", "Cold-storage clinic backup"),
                ("ALL-104", "RES-WATER", "SEC-W4", "INC-2036", 50, "dispatched", "logistics_2", "Rerouted via South Highway"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO deliveries
                (id, allocation_id, vehicle_id, origin_depot, destination_sector_id, status, eta_minutes, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("DEL-501", "ALL-101", "TRUCK-MAR-2", "Harbor Staging", "SEC-N1", "in_transit", 14, "Approaching Route 4N"),
                ("DEL-502", "ALL-102", "VAN-MED-4", "Central Depot A", "SEC-N1", "delivered", 0, "Signed by Med Team 4"),
                ("DEL-503", "ALL-103", "RIG-PWR-1", "Eastbridge Yard", "SEC-E2", "delivered", 0, "Generators online"),
                ("DEL-504", "ALL-104", "TANK-WTR-2", "Central Depot B", "SEC-W4", "delayed", 38, "Bypassing West Arterial debris"),
            ],
        )

        conn.executemany(
            """
            INSERT INTO simulation_scenarios
                (id, name, description, severity_multiplier, blocked_corridors, parameters_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "SIM-001",
                    "High-Tide Surge +1.8m",
                    "Stress-test North Harbor evacuation if seawall overtopping worsens by 40%.",
                    1.4,
                    json.dumps(["COR-3"]),
                    json.dumps({"duration_hours": 12, "reserve_boat_failure": 0}),
                    "ready",
                ),
                (
                    "SIM-002",
                    "Dual Bridge Closure",
                    "Evaluate logistics rerouting when both Route 4N and West Arterial are obstructed.",
                    1.25,
                    json.dumps(["COR-1", "COR-3"]),
                    json.dumps({"duration_hours": 8, "extra_water_demand_pct": 25}),
                    "draft",
                ),
            ],
        )

        conn.executemany(
            """
            INSERT INTO decision_history
                (id, actor, action, entity_type, entity_id, sector_id, level, details)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("DEC-001", "Alpha Marine 2", "Confirmed evacuation of 42 residents near Pier 7 berth.", "incident", "INC-2041", "SEC-N1", "critical", ""),
                ("DEC-002", "Dispatch Core", "Rerouted Water Ops 2 convoy along South Highway bypass.", "delivery", "DEL-504", "SEC-W4", "high", ""),
                ("DEC-003", "Grid Ops 1", "Isolated Substation 4B feeder; clinic cold storage stabilized.", "incident", "INC-2040", "SEC-E2", "info", ""),
                ("DEC-004", "Med Team 4", "Requested 18 additional trauma kits for Dockside triage tent.", "sector_need", "NEED-02", "SEC-N1", "high", ""),
                ("DEC-005", "Logistics 2", "Pre-positioned 180 folding cots at Central Civic Annex.", "resource", "RES-BED", "SEC-C3", "ok", ""),
                ("DEC-006", "Grid Ops 2", "Completed Southshore Clinic backup generator load test.", "incident", "INC-2035", "SEC-S5", "ok", ""),
            ],
        )
