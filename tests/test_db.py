"""Automated tests for Stage 7 SQLite Persistence Layer (src/db.py)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src import db


class TestSQLitePersistence(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_bizpilot.db"
        db.init_db(self.db_path)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_project_report_chat_roadmap_and_cascade_delete(self):
        proj = db.create_project(
            title="Minimalist Delhi Skincare",
            business_idea="Launch a skincare brand in Delhi via Instagram",
            category="Skincare",
            location="Delhi",
            budget_inr=200000,
            target_audience="18-25",
            gender="Female",
            platform="Instagram",
            db_path=self.db_path,
        )
        pid = proj["id"]

        listed = db.list_projects(db_path=self.db_path)
        self.assertEqual(len(listed), 1)
        self.assertFalse(listed[0]["has_report"])

        rep = db.save_report(
            project_id=pid,
            analytics={"data_coverage_score": 100},
            finance={"customer_price_inr": 1150.0},
            strategy={
                "executive_summary": "Launch lean with 2 hero SKUs.",
                "roadmap_90_days": [
                    {"week_range": "Weeks 1-2", "phase": "Compliance & OEM", "tasks": ["Register Udyam", "Shortlist OEM"]},
                    {"week_range": "Weeks 3-4", "phase": "Brand & Storefront", "tasks": ["Design labels"]},
                ],
            },
            citations=[{"citation_id": "S1", "source_file": "cosmetics_clean.csv"}],
            provider_used="gemini-2.5-flash",
            db_path=self.db_path,
        )
        self.assertEqual(rep["version"], 1)

        db.add_chat_message(project_id=pid, role="user", content="What about GST?", db_path=self.db_path)
        db.add_chat_message(
            project_id=pid,
            role="assistant",
            content="Check GST rules [S1].",
            citations=[{"citation_id": "S1"}],
            db_path=self.db_path,
        )

        detail = db.get_project_detail(pid, db_path=self.db_path)
        self.assertIsNotNone(detail)
        self.assertEqual(detail["report"]["analytics"]["data_coverage_score"], 100)
        self.assertEqual(len(detail["chat_messages"]), 2)
        self.assertEqual(len(detail["roadmap_tasks"]), 3)

        # Toggle first roadmap task
        t0 = detail["roadmap_tasks"][0]
        toggled = db.toggle_roadmap_task(t0["id"], True, db_path=self.db_path)
        self.assertTrue(toggled["completed"])

        # Rename & verify list_projects
        self.assertTrue(db.rename_project(pid, "Delhi Skincare v2", db_path=self.db_path))
        listed2 = db.list_projects(db_path=self.db_path)
        self.assertTrue(listed2[0]["has_report"])
        self.assertEqual(listed2[0]["title"], "Delhi Skincare v2")

        # Delete & verify cascade cleanup
        self.assertTrue(db.delete_project(pid, db_path=self.db_path))
        self.assertIsNone(db.get_project_detail(pid, db_path=self.db_path))
        self.assertEqual(len(db.list_projects(db_path=self.db_path)), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
