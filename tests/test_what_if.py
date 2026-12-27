"""Automated tests for What-If Scenario Parser & Re-runner (src/what_if.py)."""

from __future__ import annotations

import unittest

from src.analytics import run_market_analysis
from src.finance import simulate_financials
from src.what_if import parse_what_if_overrides, run_what_if_scenario


class TestWhatIfScenario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = {
            "id": "p1",
            "title": "Skincare Delhi",
            "business_idea": "Minimalist skincare serum brand in Delhi",
            "category": "Skincare",
            "location": "Delhi",
            "budget_inr": 200000.0,
            "target_audience": "18-25",
            "gender": "Female",
            "platform": "Instagram",
        }
        cls.analytics = run_market_analysis(
            idea=cls.project["business_idea"],
            category="Skincare",
            location="Delhi",
            age_group="18-25",
            gender="Female",
            platform="Instagram",
            budget_inr=200000,
        )
        cls.finance = simulate_financials(
            category="Skincare",
            platform="Instagram",
            budget_inr=200000,
            benchmark_price_inr=1150.0,
        )

    def test_budget_increase_what_if(self):
        ov = parse_what_if_overrides("What if I increase my budget to ₹5 lakh?", self.project)
        self.assertEqual(ov["budget_inr"], 500000.0)

        res = run_what_if_scenario(
            question="What if I increase my budget to ₹5 lakh?",
            project=self.project,
            original_analytics=self.analytics,
            original_finance=self.finance,
        )
        self.assertIsNotNone(res)
        self.assertEqual(res["comparison"]["original"]["budget_inr"], 200000.0)
        self.assertEqual(res["comparison"]["what_if"]["budget_inr"], 500000.0)
        self.assertGreater(
            res["comparison"]["what_if"]["allocated_marketing_budget_inr"],
            res["comparison"]["original"]["allocated_marketing_budget_inr"],
        )

    def test_category_switch_skincare_to_makeup(self):
        ov = parse_what_if_overrides("What if I change from skincare to makeup?", self.project)
        self.assertEqual(ov.get("category"), "Makeup")

        res = run_what_if_scenario(
            question="What if I change from skincare to makeup?",
            project=self.project,
            original_analytics=self.analytics,
            original_finance=self.finance,
        )
        self.assertIsNotNone(res)
        self.assertIsNotNone(res["analytics"])
        self.assertNotEqual(
            res["comparison"]["what_if"]["competitor_median_inr"],
            res["comparison"]["original"]["competitor_median_inr"],
        )

    def test_non_what_if_returns_none(self):
        res = run_what_if_scenario(
            question="Do I need a cosmetic license if I use an OEM manufacturer?",
            project=self.project,
            original_analytics=self.analytics,
            original_finance=self.finance,
        )
        self.assertIsNone(res)


if __name__ == "__main__":
    unittest.main(verbosity=2)
