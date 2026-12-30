"""Stage 6b: Quantitative RAG Retrieval Evaluation Benchmark.

Measures Hit@5, Mean Reciprocal Rank (MRR@5), and Cross-Category Leakage Rate
across 12 representative Indian founder queries. Saves summary JSON to
models/rag_eval_metrics.json.
"""

from __future__ import annotations

import json
from typing import Any

from src.config import MODELS_DIR
from src.rag_query import retrieve_for_followup

_EVAL_CASES: list[dict[str, Any]] = [
    {
        "question": "What is the median price of skincare serums in India?",
        "category": "Skincare",
        "location": "Delhi",
        "expected_domains": ["competitor"],
        "expected_keywords": ["serum", "skincare"],
        "forbid_domain": None,
    },
    {
        "question": "Which Central Delhi pincodes have high business density?",
        "category": "Skincare",
        "location": "Delhi",
        "expected_domains": ["market"],
        "expected_keywords": ["pincode", "central delhi"],
        "forbid_domain": None,
    },
    {
        "question": "Do I need a cosmetic manufacturing license if I use a third-party OEM?",
        "category": "Skincare",
        "location": "Delhi",
        "expected_domains": ["playbook"],
        "expected_keywords": ["oem", "cosmetic", "fda"],
        "forbid_domain": None,
    },
    {
        "question": "How do I reduce COD return-to-origin (RTO) on Instagram D2C orders?",
        "category": "Skincare",
        "location": "Delhi",
        "expected_domains": ["playbook"],
        "expected_keywords": ["cod", "prepaid", "rto"],
        "forbid_domain": None,
    },
    {
        "question": "What FSSAI license do I need for a cloud kitchen?",
        "category": "Cloud Kitchen",
        "location": "Mumbai",
        "expected_domains": ["playbook"],
        "expected_keywords": ["fssai", "cloud kitchen"],
        "forbid_domain": "competitor",
    },
    {
        "question": "What is the macro industrial NCF trend in Maharashtra?",
        "category": "Cloud Kitchen",
        "location": "Mumbai",
        "expected_domains": ["macro"],
        "expected_keywords": ["maharashtra", "ncf"],
        "forbid_domain": "competitor",
    },
    {
        "question": "How should an influencer ad agency price monthly retainers and handle TDS?",
        "category": "Influencer Ad Agency",
        "location": "Delhi",
        "expected_domains": ["playbook"],
        "expected_keywords": ["retainer", "tds", "agency"],
        "forbid_domain": "competitor",
    },
    {
        "question": "How do I contact micro-influencers and pitch brands for my agency?",
        "category": "Influencer Ad Agency",
        "location": "Bengaluru",
        "expected_domains": ["playbook"],
        "expected_keywords": ["creator", "roster", "brands"],
        "forbid_domain": "competitor",
    },
    {
        "question": "When are the peak demand months for fashion in the forecast?",
        "category": "Fashion",
        "location": "Delhi",
        "expected_domains": ["trend"],
        "expected_keywords": ["holt-winters", "seasonality", "peak"],
        "forbid_domain": "competitor",
    },
    {
        "question": "What are the customer personas for age 18-25 shoppers?",
        "category": "Fashion",
        "location": "Delhi",
        "expected_domains": ["customer"],
        "expected_keywords": ["18-25", "persona", "proxy"],
        "forbid_domain": "competitor",
    },
    {
        "question": "When is GST Input Tax Credit eligible for my business?",
        "category": "General",
        "location": "Delhi",
        "expected_domains": ["playbook"],
        "expected_keywords": ["input tax credit", "itc", "gst"],
        "forbid_domain": "competitor",
    },
    {
        "question": "How do Amazon and Flipkart fees compare to D2C website fees?",
        "category": "Fashion",
        "location": "Delhi",
        "expected_domains": ["playbook"],
        "expected_keywords": ["amazon", "flipkart", "fee"],
        "forbid_domain": "competitor",
    },
]


def run_rag_evaluation(top_k: int = 5) -> dict[str, Any]:
    hits = 0
    rr_sum = 0.0
    leak_cases = 0
    total_non_beauty = 0
    details = []

    for case in _EVAL_CASES:
        res = retrieve_for_followup(
            case["question"],
            category=case["category"],
            location=case["location"],
            top_k=top_k,
        )

        # Check leakage on non-beauty queries
        if case["forbid_domain"] is not None:
            total_non_beauty += 1
            if any(c["domain"] == case["forbid_domain"] for c in res):
                leak_cases += 1

        # Find first relevant rank
        first_rank = None
        for idx, chunk in enumerate(res, start=1):
            domain_ok = chunk["domain"] in case["expected_domains"]
            kw_ok = any(kw in chunk["text"].lower() for kw in case["expected_keywords"])
            if domain_ok and kw_ok:
                first_rank = idx
                break

        if first_rank is not None:
            hits += 1
            rr_sum += 1.0 / first_rank

        details.append({
            "question": case["question"],
            "category": case["category"],
            "hit": first_rank is not None,
            "first_relevant_rank": first_rank,
            "top_source": res[0]["source_file"] if res else None,
            "top_similarity": res[0]["similarity_score"] if res else None,
        })

    n = len(_EVAL_CASES)
    summary = {
        "total_queries": n,
        "top_k": top_k,
        "hit_at_5_pct": round((hits / n) * 100.0, 1),
        "mrr_at_5": round(rr_sum / n, 4),
        "non_beauty_queries": total_non_beauty,
        "cross_category_leakage_pct": round((leak_cases / max(total_non_beauty, 1)) * 100.0, 1),
        "details": details,
    }
    (MODELS_DIR / "rag_eval_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = run_rag_evaluation()
    print(f"RAG Eval ({out['total_queries']} queries): Hit@5={out['hit_at_5_pct']}% | MRR@5={out['mrr_at_5']} | Leakage={out['cross_category_leakage_pct']}%")
