"""Automated tests for Stage 8 Grounded AI Strategy Agent (src/llm_agent.py)."""

from __future__ import annotations

import unittest

from src.analytics import run_market_analysis
from src.finance import simulate_financials
from src.llm_agent import LaunchStrategy, generate_launch_strategy, stream_followup_chat
from src.rag_query import retrieve_for_followup, retrieve_for_launch_plan


class TestLLMAgent(unittest.TestCase):
    def test_strategy_schema_and_end_to_end_pipeline(self):
        inputs = {
            "idea": "Minimalist skincare serum brand for women",
            "category": "Skincare",
            "location": "Delhi",
            "age_group": "18-25",
            "gender": "Female",
            "platform": "Instagram",
            "budget_inr": 200000,
        }
        analytics = run_market_analysis(**inputs)
        median_price = analytics["modules"]["competitors"]["price_summary"]["median"]
        finance = simulate_financials(
            category="Skincare",
            platform="Instagram",
            budget_inr=200000,
            benchmark_price_inr=median_price,
        )
        citations = retrieve_for_launch_plan(
            idea=inputs["idea"],
            category=inputs["category"],
            location=inputs["location"],
            age_group=inputs["age_group"],
            platform=inputs["platform"],
        )
        strategy, provider = generate_launch_strategy(
            inputs=inputs,
            analytics=analytics,
            finance=finance,
            citations=citations,
        )
        validated = LaunchStrategy.model_validate(strategy)
        self.assertGreaterEqual(len(validated.roadmap_90_days), 4)
        self.assertTrue(len(provider) > 0)

        # Verify follow-up chat stream yields meta + tokens
        fcits = retrieve_for_followup("What about OEM cosmetic license?", category="Skincare", location="Delhi", top_k=3)
        events = list(
            stream_followup_chat(
                question="What about OEM cosmetic license?",
                project={"title": "Test", "category": "Skincare", "location": "Delhi", "budget_inr": 200000},
                analytics=analytics,
                finance=finance,
                strategy=strategy,
                citations=fcits,
            )
        )
        types_seen = {e["type"] for e in events}
        self.assertIn("meta", types_seen)
        self.assertIn("token", types_seen)


if __name__ == "__main__":
    unittest.main(verbosity=2)
