"""Deterministic What-If Scenario Parser & Re-runner for BizPilot AI.

Detects parameter changes in founder follow-up questions (budget, category,
platform, location, selling price, ad spend, CAC), re-runs Python analytics
and/or simulate_financials() deterministically, and returns a structured
Original vs. What-If comparison for both the LLM and React UI.
"""

from __future__ import annotations

import re
from typing import Any

from src.analytics import run_market_analysis
from src.finance import simulate_financials

_UNIT_MULT = {
    "k": 1_000.0,
    "thousand": 1_000.0,
    "l": 100_000.0,
    "lac": 100_000.0,
    "lacs": 100_000.0,
    "lakh": 100_000.0,
    "lakhs": 100_000.0,
    "cr": 10_000_000.0,
    "crore": 10_000_000.0,
    "crores": 10_000_000.0,
}

_CATEGORY_ALIASES: list[tuple[list[str], str]] = [
    (["makeup", "lipstick", "foundation", "kajal", "eyeshadow"], "Makeup"),
    (["skincare", "skin care", "serum", "moisturizer", "sunscreen", "cleanser"], "Skincare"),
    (["haircare", "hair care", "shampoo", "hair oil"], "Haircare"),
    (["cloud kitchen", "tiffin", "meal bowl", "restaurant", "bakery", "cafe", "food"], "Cloud Kitchen"),
    (["fashion", "clothing", "apparel", "streetwear", "boutique", "footwear"], "Fashion"),
    (["saas", "software", "web app", "mobile app"], "SaaS"),
]

_PLATFORM_ALIASES: list[tuple[list[str], str]] = [
    (["zomato", "swiggy", "food aggregator"], "Zomato/Swiggy"),
    (["amazon", "flipkart", "nykaa", "myntra", "marketplace"], "Amazon/Flipkart"),
    (["hybrid", "omnichannel", "online and offline"], "Hybrid"),
    (["offline", "physical store", "retail store", "pop-up", "stall"], "Offline"),
    (["instagram", "d2c", "own website"], "Instagram"),
]

_LOCATION_ALIASES = [
    "Delhi", "Mumbai", "Bengaluru", "Bangalore", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Jaipur", "Ahmedabad", "Gurugram", "Noida",
]


def _parse_indian_amount(num_str: str, unit_str: str | None) -> float:
    val = float(num_str.replace(",", ""))
    if unit_str:
        val *= _UNIT_MULT.get(unit_str.strip().lower(), 1.0)
    return round(val, 2)


def parse_what_if_overrides(
    question: str,
    current_project: dict[str, Any],
) -> dict[str, Any]:
    """Extract explicit scenario overrides from natural-language follow-up question."""
    q = question.strip()
    ql = q.lower()
    overrides: dict[str, Any] = {}

    # 1. Budget detection
    cur_budget = float(current_project.get("budget_inr", 200000.0))
    if re.search(r"\b(double|2x)\b.*\bbudget\b|\bbudget\b.*\b(double|2x)\b", ql):
        overrides["budget_inr"] = round(cur_budget * 2.0, 2)
    elif re.search(r"\b(half|50%)\b.*\bbudget\b|\bbudget\b.*\b(half|50%)\b", ql):
        overrides["budget_inr"] = round(cur_budget * 0.5, 2)
    else:
        m_bud = re.search(
            r"\bbudget\b[^0-9₹]{0,20}(?:to|at|of|is|=|rs\.?|inr|₹)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(k|thousand|lakhs?|lacs?|l|crores?|cr)?\b",
            ql,
        )
        if not m_bud:
            m_bud = re.search(
                r"(?:increase|raise|reduce|cut|lower|set|with)\s+(?:my\s+)?(?:budget|capital)\s+(?:to|at|by)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(k|thousand|lakhs?|lacs?|l|crores?|cr)?\b",
                ql,
            )
        if m_bud:
            amt = _parse_indian_amount(m_bud.group(1), m_bud.group(2))
            if amt >= 1000 and amt != cur_budget:
                overrides["budget_inr"] = amt

    # 2. Selling price detection
    m_price = re.search(
        r"\b(?:selling\s+)?price\b[^0-9₹]{0,18}(?:to|at|of|is|=|rs\.?|inr|₹)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(k)?\b",
        ql,
    )
    if m_price:
        p = _parse_indian_amount(m_price.group(1), m_price.group(2))
        if p > 0:
            overrides["selling_price_inr"] = p

    # 3. Monthly ad spend detection (supports explicit 0 / zero)
    if re.search(r"\b(?:zero|no|0)\s+(?:monthly\s+)?(?:ad|ads|advertising|marketing)\s*(?:spend|budget)?\b", ql):
        overrides["monthly_ad_spend_inr"] = 0.0
    else:
        m_ad = re.search(
            r"\b(?:monthly\s+)?(?:ad|ads|advertising)\s*(?:spend|budget)\b[^0-9₹]{0,18}(?:to|at|of|is|=|rs\.?|inr|₹)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\s*(k|lakhs?|lacs?|l)?\b",
            ql,
        )
        if m_ad:
            overrides["monthly_ad_spend_inr"] = _parse_indian_amount(m_ad.group(1), m_ad.group(2))

    # 4. CAC detection
    m_cac = re.search(
        r"\bcac\b[^0-9₹]{0,15}(?:to|at|of|is|=|rs\.?|inr|₹)?\s*(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d+)?)\b",
        ql,
    )
    if m_cac:
        overrides["estimated_cac_inr"] = _parse_indian_amount(m_cac.group(1), None)

    # 5. Category switch detection (only if switching or explicitly naming a different category)
    cur_cat = str(current_project.get("category", "")).strip().lower()
    has_switch_cue = any(w in ql for w in ["change", "switch", "instead", "pivot", "from", "to ", "what if", "move to"])
    if has_switch_cue:
        for kws, label in _CATEGORY_ALIASES:
            if any(re.search(rf"\b{re.escape(k)}\b", ql) for k in kws):
                # Avoid matching the "from X" part when "from X to Y" is written
                from_match = re.search(r"\bfrom\s+([a-z\s]+?)\s+to\b", ql)
                if from_match and any(k in from_match.group(1) for k in kws):
                    continue
                if label.lower() != cur_cat:
                    overrides["category"] = label
                    break

    # 6. Platform switch detection
    cur_plat = str(current_project.get("platform", "")).strip().lower()
    if has_switch_cue:
        for kws, label in _PLATFORM_ALIASES:
            if any(re.search(rf"\b{re.escape(k)}\b", ql) for k in kws):
                if label.lower() != cur_plat:
                    overrides["platform"] = label
                    break

    # 7. Location switch detection
    cur_loc = str(current_project.get("location", "")).strip().lower()
    if has_switch_cue:
        for city in _LOCATION_ALIASES:
            if re.search(rf"\b{re.escape(city.lower())}\b", ql) and city.lower() not in cur_loc:
                overrides["location"] = "Bengaluru" if city.lower() == "bangalore" else city
                break

    return overrides


def run_what_if_scenario(
    *,
    question: str,
    project: dict[str, Any],
    original_analytics: dict[str, Any],
    original_finance: dict[str, Any],
) -> dict[str, Any] | None:
    """Re-run analytics/finance deterministically if question proposes a scenario change."""
    overrides = parse_what_if_overrides(question, project)
    if not overrides:
        return None

    new_cat = overrides.get("category", project["category"])
    new_loc = overrides.get("location", project["location"])
    new_plat = overrides.get("platform", project["platform"])
    new_budget = float(overrides.get("budget_inr", project["budget_inr"]))

    cat_or_loc_changed = ("category" in overrides) or ("location" in overrides)

    if cat_or_loc_changed:
        new_analytics = run_market_analysis(
            idea=f"{project.get('business_idea', '')} (What-if: {new_cat} in {new_loc})",
            category=new_cat,
            location=new_loc,
            age_group=project.get("target_audience", "18-25"),
            gender=project.get("gender", "All"),
            platform=new_plat,
            budget_inr=new_budget,
        )
        comp = new_analytics["modules"]["competitors"]
        benchmark_price = comp.get("price_summary", {}).get("median") if comp.get("matched") else None
    else:
        new_analytics = None
        comp = original_analytics["modules"]["competitors"]
        benchmark_price = comp.get("price_summary", {}).get("median") if comp.get("matched") else None

    # Keep original selling price override ONLY if user didn't change category and didn't set a new price
    if "selling_price_inr" in overrides:
        price_override = overrides["selling_price_inr"]
        bench_arg = None
    elif not ("category" in overrides):
        price_override = original_finance.get("customer_price_inr")
        bench_arg = None
    else:
        price_override = None
        bench_arg = benchmark_price

    new_finance = simulate_financials(
        category=new_cat,
        platform=new_plat,
        budget_inr=new_budget,
        idea=project.get("business_idea", ""),
        benchmark_price_inr=bench_arg,
        selling_price_inr=price_override,
        monthly_ad_spend_inr=overrides.get("monthly_ad_spend_inr"),
        estimated_cac_inr=overrides.get("estimated_cac_inr"),
    )

    changes: list[str] = []
    if "budget_inr" in overrides:
        changes.append(f"Budget: ₹{float(project['budget_inr']):,.0f} → ₹{new_budget:,.0f}")
    if "category" in overrides:
        changes.append(f"Category: {project['category']} → {new_cat}")
    if "platform" in overrides:
        changes.append(f"Platform: {project['platform']} → {new_plat}")
    if "location" in overrides:
        changes.append(f"Location: {project['location']} → {new_loc}")
    if "selling_price_inr" in overrides:
        changes.append(f"Selling Price: ₹{original_finance.get('customer_price_inr'):,.0f} → ₹{overrides['selling_price_inr']:,.0f}")
    if "monthly_ad_spend_inr" in overrides:
        changes.append(f"Monthly Ad Spend: ₹{overrides['monthly_ad_spend_inr']:,.0f}/mo")
    if "estimated_cac_inr" in overrides:
        changes.append(f"New Customer CAC: ₹{overrides['estimated_cac_inr']:,.0f}")

    def _snapshot(fin: dict[str, Any], ana: dict[str, Any] | None) -> dict[str, Any]:
        base = fin.get("scenarios", {}).get("base", {})
        comp_m = ana["modules"]["competitors"] if ana else {}
        return {
            "budget_inr": fin["inputs_resolved"]["budget_inr"],
            "category_preset": fin["inputs_resolved"]["category_preset"],
            "platform_preset": fin["inputs_resolved"]["platform_preset"],
            "customer_price_inr": fin["customer_price_inr"],
            "net_selling_price_inr": fin["net_selling_price_inr"],
            "gross_margin_pct": fin["gross_margin_pct"],
            "contribution_after_acquisition_inr": fin["contribution_after_acquisition_inr"],
            "break_even_units_incl_acquisition": fin["break_even_units_incl_acquisition"],
            "initial_launch_expenditure_inr": fin["initial_launch_expenditure_inr"],
            "allocated_marketing_budget_inr": fin["startup_allocation"]["allocated_marketing_budget_inr"],
            "base_year1_revenue_ex_gst_inr": base.get("year1_revenue_ex_gst_inr"),
            "base_year1_operating_profit_inr": base.get("year1_operating_profit_inr"),
            "base_cash_payback_month": base.get("cash_investment_payback_month"),
            "competitor_median_inr": comp_m.get("price_summary", {}).get("median") if comp_m.get("matched") else None,
            "data_coverage_score": ana.get("data_coverage_score") if ana else None,
        }

    return {
        "detected_changes": changes,
        "overrides": overrides,
        "updated_inputs": {
            "category": new_cat,
            "location": new_loc,
            "platform": new_plat,
            "budget_inr": new_budget,
        },
        "comparison": {
            "original": _snapshot(original_finance, original_analytics),
            "what_if": _snapshot(new_finance, new_analytics or original_analytics),
        },
        "finance": new_finance,
        "analytics": new_analytics,
    }
