"""Automated RAG Retrieval Quality & Zero-Leakage Tests."""

from __future__ import annotations

import unittest

from src.rag_eval import run_rag_evaluation


class TestRAGEval(unittest.TestCase):
    def test_rag_hit_rate_and_zero_leakage(self):
        res = run_rag_evaluation(top_k=5)
        self.assertGreaterEqual(res["hit_at_5_pct"], 80.0)
        self.assertGreaterEqual(res["mrr_at_5"], 0.6)
        self.assertEqual(res["cross_category_leakage_pct"], 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
