"""Automated integration tests for Stage 9 FastAPI Backend Server (api/main.py)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import api.main as api_main


def _parse_sse(raw: str) -> list[tuple[str, dict]]:
    events = []
    for block in raw.strip().split("\n\n"):
        if not block.strip():
            continue
        ev_name = "message"
        data_line = "{}"
        for line in block.splitlines():
            if line.startswith("event:"):
                ev_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_line = line.split(":", 1)[1].strip()
        events.append((ev_name, json.loads(data_line)))
    return events


class TestFastAPIBackend(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.test_db = Path(self.tmp_dir.name) / "api_test.db"
        self.patcher = patch.object(api_main, "_get_db_path", return_value=self.test_db)
        self.patcher.start()
        self.client = TestClient(api_main.app)

    def tearDown(self):
        self.patcher.stop()
        self.tmp_dir.cleanup()

    def test_health_metrics_and_data_quality(self):
        h = self.client.get("/api/health")
        self.assertEqual(h.status_code, 200)
        body = h.json()
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body["chroma_ready"])
        self.assertTrue(body["ml_models_ready"])

        m = self.client.get("/api/models/metrics")
        self.assertEqual(m.status_code, 200)
        self.assertIn("cosmetics_price_model", m.json()["metrics"])

        dq = self.client.get("/api/data/quality")
        self.assertEqual(dq.status_code, 200)
        self.assertIn("delhi_enterprises", dq.json())

        pred = self.client.post(
            "/api/models/predict-price",
            json={"category": "skincare", "subcategory": "serum", "website": "Amazon", "form": "Liquid", "rating": 4.3},
        )
        self.assertEqual(pred.status_code, 200)
        self.assertGreater(pred.json()["predicted_price_inr"], 0)

    def test_finance_simulate_valid_and_invalid(self):
        ok = self.client.post(
            "/api/finance/simulate",
            json={
                "category": "Skincare",
                "platform": "Instagram",
                "budget_inr": 200000,
                "selling_price_inr": 1180,
                "gst_rate_pct": 18,
                "price_includes_gst": True,
                "monthly_ad_spend_inr": 0,
            },
        )
        self.assertEqual(ok.status_code, 200)
        data = ok.json()
        self.assertEqual(data["net_selling_price_inr"], 1000.0)
        self.assertEqual(data["scenarios"]["base"]["year1_marketing_spend_inr"], 0.0)

        bad = self.client.post(
            "/api/finance/simulate",
            json={"category": "Skincare", "budget_inr": 200000, "selling_price_inr": -50},
        )
        self.assertEqual(bad.status_code, 422)

    def test_launch_stream_chat_roadmap_and_crud(self):
        resp = self.client.post(
            "/api/launch/stream",
            json={
                "idea": "Minimalist skincare serum brand in Delhi",
                "category": "Skincare",
                "location": "Delhi",
                "budget_inr": 200000,
                "age_group": "18-25",
                "gender": "Female",
                "platform": "Instagram",
            },
        )
        self.assertEqual(resp.status_code, 200)
        events = _parse_sse(resp.text)
        ev_names = [e[0] for e in events]
        self.assertIn("step", ev_names)
        self.assertEqual(ev_names[-1], "complete")

        complete_data = events[-1][1]
        pid = complete_data["project_id"]
        detail = complete_data["detail"]
        self.assertEqual(detail["report"]["analytics"]["data_coverage_score"], 100)
        self.assertGreaterEqual(len(detail["roadmap_tasks"]), 4)

        # List projects
        listed = self.client.get("/api/projects").json()["projects"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["id"], pid)

        # Toggle roadmap task
        tid = detail["roadmap_tasks"][0]["id"]
        tog = self.client.patch(f"/api/roadmap/{tid}", json={"completed": True})
        self.assertEqual(tog.status_code, 200)
        self.assertTrue(tog.json()["task"]["completed"])

        # Stream follow-up chat
        chat_resp = self.client.post(
            f"/api/projects/{pid}/chat/stream",
            json={"question": "Do I need a cosmetic license if I use an OEM?"},
        )
        self.assertEqual(chat_resp.status_code, 200)
        chat_events = _parse_sse(chat_resp.text)
        chat_names = [e[0] for e in chat_events]
        self.assertIn("citations", chat_names)
        self.assertIn("token", chat_names)
        self.assertEqual(chat_names[-1], "done")

        # Rename & delete project
        ren = self.client.patch(f"/api/projects/{pid}", json={"title": "Delhi Glow Serum"})
        self.assertEqual(ren.status_code, 200)
        self.assertEqual(ren.json()["title"], "Delhi Glow Serum")

        dele = self.client.delete(f"/api/projects/{pid}")
        self.assertEqual(dele.status_code, 200)
        self.assertEqual(self.client.get(f"/api/projects/{pid}").status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
