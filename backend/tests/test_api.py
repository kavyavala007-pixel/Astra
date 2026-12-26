"""Basic CRUD, validation, and error-handling tests for the CRISISIQ FastAPI backend."""

from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

import database.connection as db_conn
from backend.main import app


class CrisisIQApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls._orig_db_path = db_conn.DATABASE_PATH
        test_db = Path(cls._tmpdir.name) / "test_crisisiq.db"
        db_conn.DATABASE_PATH = test_db
        db_conn.init_db(db_path=test_db, seed=True)
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        db_conn.DATABASE_PATH = cls._orig_db_path
        cls._tmpdir.cleanup()

    def test_health_and_seeded_lists(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["database"], "connected")

        for path in [
            "/api/sectors",
            "/api/population-estimates",
            "/api/sector-needs",
            "/api/incidents",
            "/api/resources",
            "/api/allocations",
            "/api/deliveries",
            "/api/scenarios",
            "/api/decisions",
        ]:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"GET {path} failed")
            self.assertIsInstance(res.json(), list)
            self.assertGreater(len(res.json()), 0, f"Expected seeded rows at {path}")

    def test_sector_population_need_crud(self):
        # Create sector
        sec = self.client.post(
            "/api/sectors",
            json={
                "id": "SEC-T1",
                "name": "Test Sector",
                "zone": "Zone Z",
                "severity": "moderate",
                "status": "Testing",
                "x": 50,
                "y": 50,
                "radius": 10,
            },
        )
        self.assertEqual(sec.status_code, 201)

        # Duplicate sector -> 409
        dup = self.client.post(
            "/api/sectors",
            json={
                "id": "SEC-T1",
                "name": "Duplicate",
                "zone": "Zone Z",
                "severity": "low",
                "status": "Dup",
                "x": 10,
                "y": 10,
                "radius": 5,
            },
        )
        self.assertEqual(dup.status_code, 409)

        # Update sector
        upd = self.client.patch("/api/sectors/SEC-T1", json={"severity": "high"})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["severity"], "high")

        # Create population estimate & sector need
        pop = self.client.post(
            "/api/population-estimates",
            json={"sector_id": "SEC-T1", "total_population": 5000, "displaced_estimate": 200},
        )
        self.assertEqual(pop.status_code, 201)
        pop_id = pop.json()["id"]

        need = self.client.post(
            "/api/sector-needs",
            json={
                "sector_id": "SEC-T1",
                "resource_type": "Water",
                "quantity_needed": 100,
                "urgency": "high",
                "unit": "pallets",
            },
        )
        self.assertEqual(need.status_code, 201)
        need_id = need.json()["id"]

        # Clean up (cascades pop & need too, delete explicitly first to test DELETE routes)
        self.assertEqual(self.client.delete(f"/api/population-estimates/{pop_id}").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/sector-needs/{need_id}").status_code, 200)
        self.assertEqual(self.client.delete("/api/sectors/SEC-T1").status_code, 200)
        self.assertEqual(self.client.get("/api/sectors/SEC-T1").status_code, 404)

    def test_incident_crud_and_validation(self):
        # Invalid severity -> 422
        bad = self.client.post(
            "/api/incidents",
            json={
                "title": "Bad severity",
                "sector_id": "SEC-N1",
                "type": "Test",
                "severity": "extreme",
            },
        )
        self.assertEqual(bad.status_code, 422)

        # Create valid incident
        inc = self.client.post(
            "/api/incidents",
            json={
                "title": "Test levee leak",
                "sector_id": "SEC-N1",
                "type": "Flooding",
                "severity": "high",
                "affected": 300,
                "priority_score": 77,
            },
        )
        self.assertEqual(inc.status_code, 201)
        inc_id = inc.json()["id"]

        # Update status -> records decision history
        upd = self.client.patch(f"/api/incidents/{inc_id}", json={"status": "resolved"})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["status"], "resolved")

        decisions = self.client.get("/api/decisions?entity_type=incident&limit=10").json()
        self.assertTrue(any(d["entity_id"] == inc_id for d in decisions))

        # Delete
        self.assertEqual(self.client.delete(f"/api/incidents/{inc_id}").status_code, 200)

    def test_resource_allocation_delivery_flow(self):
        # Create resource
        res = self.client.post(
            "/api/resources",
            json={
                "id": "RES-TST",
                "name": "Test Blankets",
                "category": "Shelter",
                "total": 100,
                "deployed": 20,
                "unit": "packs",
                "depot": "Test Depot",
            },
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["available"], 80)

        # Over-allocation -> 409
        over = self.client.post(
            "/api/allocations",
            json={"resource_id": "RES-TST", "sector_id": "SEC-C3", "quantity": 95},
        )
        self.assertEqual(over.status_code, 409)

        # Valid allocation updates inventory atomically
        alloc = self.client.post(
            "/api/allocations",
            json={"resource_id": "RES-TST", "sector_id": "SEC-C3", "quantity": 30},
        )
        self.assertEqual(alloc.status_code, 201)
        alloc_id = alloc.json()["id"]

        after = self.client.get("/api/resources/RES-TST").json()
        self.assertEqual(after["deployed"], 50)
        self.assertEqual(after["available"], 50)

        # Create & update delivery
        dlv = self.client.post(
            "/api/deliveries",
            json={
                "allocation_id": alloc_id,
                "vehicle_id": "VAN-TST-1",
                "origin_depot": "Test Depot",
                "destination_sector_id": "SEC-C3",
                "eta_minutes": 18,
            },
        )
        self.assertEqual(dlv.status_code, 201)
        dlv_id = dlv.json()["id"]

        upd_dlv = self.client.patch(f"/api/deliveries/{dlv_id}", json={"status": "delivered"})
        self.assertEqual(upd_dlv.status_code, 200)
        self.assertIsNotNone(upd_dlv.json()["delivered_at"])

        # Delete allocation restores inventory
        self.assertEqual(self.client.delete(f"/api/allocations/{alloc_id}").status_code, 200)
        restored = self.client.get("/api/resources/RES-TST").json()
        self.assertEqual(restored["deployed"], 20)
        self.assertEqual(restored["available"], 80)

        self.assertEqual(self.client.delete("/api/resources/RES-TST").status_code, 200)

    def test_scenario_and_decision_crud(self):
        sc = self.client.post(
            "/api/scenarios",
            json={
                "name": "Test Surge Scenario",
                "severity_multiplier": 1.6,
                "blocked_corridors": ["COR-1"],
                "parameters": {"hours": 6},
            },
        )
        self.assertEqual(sc.status_code, 201)
        sc_id = sc.json()["id"]
        self.assertEqual(sc.json()["blocked_corridors"], ["COR-1"])

        upd = self.client.patch(f"/api/scenarios/{sc_id}", json={"status": "ready"})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["status"], "ready")

        dec = self.client.post(
            "/api/decisions",
            json={
                "actor": "Test Runner",
                "action": "Verified decision endpoint",
                "entity_type": "scenario",
                "entity_id": sc_id,
                "level": "ok",
            },
        )
        self.assertEqual(dec.status_code, 201)
        dec_id = dec.json()["id"]

        self.assertEqual(self.client.delete(f"/api/decisions/{dec_id}").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/scenarios/{sc_id}").status_code, 200)


if __name__ == "__main__":
    unittest.main()
