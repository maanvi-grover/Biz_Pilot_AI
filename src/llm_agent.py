"""Stage 8: Grounded AI Strategy Agent (Google Gemini primary + Local Ollama fallback).

Generates structured 7-module business launch strategies and streams grounded
follow-up chat responses. Never invents or recalculates financial math —
all rupee metrics come directly from src/finance.py and factual claims cite
[S1], [S2], ... from src/rag_query.py.
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterator

import httpx
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from src.config import GEMINI_API_KEY, GEMINI_MODEL, OLLAMA_BASE_URL, OLLAMA_MODEL
from src.rag_query import format_citations_for_prompt


# ---------------------------------------------------------------------------
# Strict Output Schema (7 Core Modules + 90-Day Roadmap)
# ---------------------------------------------------------------------------
class RoadmapPhase(BaseModel):
    week_range: str = Field(..., description="e.g. 'Weeks 1-2'")
    phase: str = Field(..., description="Phase title, e.g. 'Compliance & OEM'")
    tasks: list[str] = Field(..., min_length=2, max_length=6)


class LaunchStrategy(BaseModel):
    executive_summary: str
    market_research: str
    competitor_analysis: str
    target_customer_analysis: str
    financial_narrative: str
    marketing_strategy: str
    roadmap_90_days: list[RoadmapPhase] = Field(..., min_length=4, max_length=6)
    risks_and_next_actions: list[str] = Field(..., min_length=3, max_length=6)


def _has_valid_gemini_key() -> bool:
    return bool(GEMINI_API_KEY) and GEMINI_API_KEY != "your_gemini_api_key_here"


def _compact_context(
    inputs: dict[str, Any],
    analytics: dict[str, Any],
    finance: dict[str, Any],
    citations: list[dict[str, Any]],
) -> str:
    """Build a concise, high-signal grounding context for Gemini / Ollama."""
    dm = analytics["modules"]["delhi_market"]
    comp = analytics["modules"]["competitors"]
    cust = analytics["modules"]["customer_behavior"]
    macro = analytics["modules"]["macro_asi"]
    trends = analytics["modules"]["trends"]

    comp_brief: dict[str, Any] = {"matched": comp.get("matched")}
    if comp.get("matched"):
        comp_brief.update({
            "total_products": comp.get("total_products"),
            "unique_brands": comp.get("unique_brands"),
            "price_summary_inr": comp.get("price_summary"),
            "top_brands": comp.get("top_brands", [])[:5],
            "platforms": comp.get("platforms", []),
        })
    else:
        comp_brief["reason"] = comp.get("reason")

    payload = {
        "founder_inputs": inputs,
        "data_coverage_score": analytics.get("data_coverage_score"),
        "analytics_summary": {
            "delhi_market": {
                "matched_sector": dm.get("matched_sector"),
                "is_exact_location_match": dm.get("is_exact_location_match"),
                "matched_businesses": dm.get("matched_businesses"),
                "top_pincodes": dm.get("top_pincodes", [])[:5],
                "emerging_pincodes": dm.get("emerging_pincodes", [])[:5],
                "warnings": dm.get("warnings", []),
            },
            "competitors": comp_brief,
            "customer_behavior": {
                "segment_size": cust.get("segment_size"),
                "avg_review_rating": cust.get("avg_review_rating"),
                "avg_previous_purchases": cust.get("avg_previous_purchases"),
                "top_frequencies": cust.get("purchase_frequency", [])[:3],
                "warnings": cust.get("warnings", []),
            },
            "macro_asi": {
                "selected_state": macro.get("selected_state"),
                "state_ncf_latest": {
                    "year": macro.get("state_ncf", {}).get("latest_year"),
                    "value_inr_crore": macro.get("state_ncf", {}).get("latest_value_inr_crore"),
                    "yoy_pct": macro.get("state_ncf", {}).get("latest_yoy_pct"),
                },
            },
            "trends": {
                "peak_months": trends.get("series_1_peak_months"),
                "slow_months": trends.get("series_1_slow_months"),
                "warning": trends.get("warning"),
            },
        },
        "verified_python_financials": {
            "business_archetype": finance.get("inputs_resolved", {}).get("business_archetype"),
            "unit_label": finance.get("inputs_resolved", {}).get("unit_label", "orders"),
            "customer_price_inr": finance.get("customer_price_inr"),
            "net_selling_price_ex_gst_inr": finance.get("net_selling_price_inr"),
            "output_gst_per_unit_inr": finance.get("output_gst_per_unit_inr"),
            "cogs_per_unit_inr": finance.get("cogs_per_unit_inr"),
            "variable_cost_per_unit_inr": finance.get("variable_cost_per_unit_inr"),
            "gross_margin_pct": finance.get("gross_margin_pct"),
            "contribution_ex_cac_inr": finance.get("contribution_ex_cac_inr"),
            "expected_cac_per_order_inr": finance.get("expected_cac_per_order_inr"),
            "contribution_after_acquisition_inr": finance.get("contribution_after_acquisition_inr"),
            "break_even_units_incl_acquisition": finance.get("break_even_units_incl_acquisition"),
            "break_even_revenue_ex_gst_inr": finance.get("break_even_revenue_ex_gst_inr"),
            "initial_launch_expenditure_inr": finance.get("initial_launch_expenditure_inr"),
            "actual_capex_inr": finance.get("actual_capex_inr"),
            "allocated_marketing_budget_inr": finance.get("startup_allocation", {}).get("allocated_marketing_budget_inr"),
            "working_capital_reserve_inr": finance.get("startup_allocation", {}).get("working_capital_reserve_inr"),
            "base_year1_revenue_ex_gst_inr": finance.get("scenarios", {}).get("base", {}).get("year1_revenue_ex_gst_inr"),
            "base_year1_operating_profit_inr": finance.get("scenarios", {}).get("base", {}).get("year1_operating_profit_inr"),
            "base_ending_cash_inr": finance.get("scenarios", {}).get("base", {}).get("ending_cash_inr"),
            "base_first_profitable_month": finance.get("break_even", {}).get("base_first_profitable_month"),
            "base_cash_payback_month": finance.get("break_even", {}).get("base_cash_investment_payback_month"),
            "ltv_inr": finance.get("ltv_inr"),
            "ltv_cac_ratio": finance.get("ltv_cac_ratio"),
            "warnings": finance.get("warnings", []),
        },
    }

    rag_block = format_citations_for_prompt(citations)
    return (
        "=== STRUCTURED PYTHON DATA (VERIFIED FACTS & DETERMINISTIC MATH) ===\n"
        + json.dumps(payload, indent=2, ensure_ascii=False)
        + "\n\n=== RETRIEVED RAG SOURCES (CITE INLINE AS [S1], [S2], ...) ===\n"
        + rag_block
    )


_SYSTEM_PROMPT = """You are BizPilot AI, an expert Indian startup launch strategist.
Strict rules you MUST follow:
1. NEVER invent, alter, or recalculate any rupee figures, margins, break-even units, or statistics. Use ONLY the exact numbers provided in STRUCTURED PYTHON DATA.
2. Cite retrieved RAG facts inline using [S1], [S2], etc.
3. Explicitly respect data scope caveats:
   - Delhi enterprise data covers ONLY Central Delhi (do not claim it covers all of Delhi or other cities).
   - Customer behavior data is a Global/US fashion proxy in USD (never cite it as Indian pricing).
   - If competitors.matched is false, state clearly that no direct product catalog exists for this category rather than inventing competitors.
4. Distinguish clearly between Verified Data, Estimated Model Assumptions, and Professional Verification items (GST/FSSAI/licenses).
5. Adapt your language to the business_archetype in verified_python_financials (e.g. if 'service_agency' such as an influencer ad agency, NEVER talk about shipping boxes, physical inventory, or product orders — focus on client retainers, creator/contractor payouts, outreach, and portfolio).
6. Return ONLY valid JSON matching the requested schema."""


def _extract_json_block(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence:
        cleaned = fence.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def _deterministic_strategy_fallback(
    inputs: dict[str, Any],
    analytics: dict[str, Any],
    finance: dict[str, Any],
    citations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Safe offline fallback when neither Gemini API key nor local Ollama is available."""
    dm = analytics["modules"]["delhi_market"]
    comp = analytics["modules"]["competitors"]
    macro = analytics["modules"]["macro_asi"]
    top_cit = f"[{citations[0]['citation_id']}]" if citations else ""

    if comp.get("matched"):
        ps = comp.get("price_summary", {})
        comp_txt = (
            f"Verified Indian catalog covers {comp.get('total_products')} products across {comp.get('unique_brands')} brands "
            f"(median price ₹{ps.get('median')}, IQR ₹{ps.get('q25')}–₹{ps.get('q75')}). "
            f"Focus on clear differentiation rather than competing on deep discounts alone {top_cit}."
        )
    else:
        comp_txt = f"{comp.get('reason')} Use local competitor mystery-shopping in {inputs.get('location')} before finalizing SKU pricing."

    be_units = finance.get("break_even_units_incl_acquisition")
    be_txt = f"{be_units} orders/month (₹{finance.get('break_even_revenue_ex_gst_inr'):,.2f} ex-GST)" if be_units is not None else "Not achievable until unit contribution becomes positive"

    strat = LaunchStrategy(
        executive_summary=(
            f"Launch plan for '{inputs.get('idea')}' in {inputs.get('location')} ({inputs.get('platform')}) "
            f"with ₹{inputs.get('budget_inr'):,.0f} budget. Data coverage score: {analytics.get('data_coverage_score')}/100. "
            f"Estimated net selling price is ₹{finance.get('net_selling_price_inr'):,.2f} ex-GST "
            f"(customer price ₹{finance.get('customer_price_inr'):,.2f}), yielding {finance.get('gross_margin_pct')}% gross margin."
        ),
        market_research=(
            f"Central Delhi benchmark shows {dm.get('matched_businesses'):,} enterprises in {dm.get('matched_sector')} "
            f"(scope: Central Delhi only). Macro ASI NCF for {macro.get('selected_state')} reached "
            f"₹{macro.get('state_ncf', {}).get('latest_value_inr_crore')} Cr in {macro.get('state_ncf', {}).get('latest_year')} {top_cit}."
        ),
        competitor_analysis=comp_txt,
        target_customer_analysis=(
            f"Target audience {inputs.get('age_group')} ({inputs.get('gender', 'All')}) on {inputs.get('platform')}. "
            "Global behavioral proxy highlights purchase cadence and repeat-order sensitivity; validate local willingness to pay in India via small-batch pre-orders."
        ),
        financial_narrative=(
            f"Initial launch expenditure is ₹{finance.get('initial_launch_expenditure_inr'):,.2f} (including ₹{finance.get('actual_capex_inr'):,.2f} CapEx), "
            f"keeping ₹{finance.get('startup_allocation', {}).get('allocated_marketing_budget_inr'):,.2f} for marketing and "
            f"₹{finance.get('startup_allocation', {}).get('working_capital_reserve_inr'):,.2f} as working capital reserve. "
            f"Break-even requires {be_txt}. Base Year-1 projected revenue is ₹{finance.get('scenarios', {}).get('base', {}).get('year1_revenue_ex_gst_inr'):,.2f} ex-GST."
        ),
        marketing_strategy=(
            f"Keep ad spend capped within your allocated ₹{finance.get('startup_allocation', {}).get('allocated_marketing_budget_inr'):,.2f} pool. "
            f"Prioritize UGC Reels, creator seeding, prepaid UPI incentives to curb COD returns, and WhatsApp repeat nudges."
        ),
        roadmap_90_days=[
            RoadmapPhase(week_range="Weeks 1-2", phase="Validation & Compliance", tasks=["Complete MSME Udyam & check GST/OEM/FSSAI requirements with a CA", "Finalize 1–3 hero SKUs & supplier quotes"]),
            RoadmapPhase(week_range="Weeks 3-4", phase="Brand & Storefront", tasks=["Lock packaging, MRP/ex-GST pricing & labels", "Set up storefront/listings and UPI prepaid checkout"]),
            RoadmapPhase(week_range="Weeks 5-8", phase="Soft Launch & Creators", tasks=["Seed micro-creators for UGC Reels", "Run controlled test ads and track actual CAC vs. ₹" + str(finance.get("expected_cac_per_order_inr"))]),
            RoadmapPhase(week_range="Weeks 9-12", phase="Retention & Scale", tasks=["Launch WhatsApp repeat-order flow", "Review Month-1 cashflow & restock top-selling SKU"]),
        ],
        risks_and_next_actions=[
            "Verify GST registration, HSN rate, and Input Tax Credit rules with a Chartered Accountant.",
            "Monitor actual CAC and COD return rate weekly against model assumptions.",
            "Protect your working capital reserve; avoid fixed retainers until repeat demand is proven.",
        ],
    )
    return strat.model_dump()


def generate_launch_strategy(
    *,
    inputs: dict[str, Any],
    analytics: dict[str, Any],
    finance: dict[str, Any],
    citations: list[dict[str, Any]],
) -> tuple[dict[str, Any], str]:
    """Generate structured 7-module strategy using Gemini -> Ollama -> deterministic fallback."""
    context = _compact_context(inputs, analytics, finance, citations)
    user_prompt = (
        f"{context}\n\n"
        "Generate a crisp, actionable, founder-ready business launch strategy as JSON matching the schema. "
        "Include 4 to 6 weekly phases in roadmap_90_days (each with 2 to 5 concrete tasks)."
    )

    # 1. Primary: Google Gemini
    if _has_valid_gemini_key():
        try:
            client = genai.Client(api_key=GEMINI_API_KEY)
            resp = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=LaunchStrategy,
                    temperature=0.3,
                ),
            )
            parsed = LaunchStrategy.model_validate_json(resp.text)
            return parsed.model_dump(), f"gemini:{GEMINI_MODEL}"
        except Exception:
            pass  # Fall through cleanly to local Ollama

    # 2. Fallback: Local Ollama
    try:
        schema_hint = json.dumps(LaunchStrategy.model_json_schema(), indent=2)
        with httpx.Client(timeout=90.0) as client:
            r = client.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "format": "json",
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _SYSTEM_PROMPT + "\nJSON Schema:\n" + schema_hint},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            r.raise_for_status()
            raw_content = r.json()["message"]["content"]
            parsed = LaunchStrategy.model_validate(_extract_json_block(raw_content))
            return parsed.model_dump(), f"ollama:{OLLAMA_MODEL}"
    except Exception:
        pass

    # 3. Safe offline deterministic fallback
    return _deterministic_strategy_fallback(inputs, analytics, finance, citations), "deterministic_fallback"


def stream_followup_chat(
    *,
    question: str,
    project: dict[str, Any],
    analytics: dict[str, Any],
    finance: dict[str, Any],
    strategy: dict[str, Any],
    citations: list[dict[str, Any]],
    history: list[dict[str, Any]] | None = None,
    what_if: dict[str, Any] | None = None,
) -> Iterator[dict[str, str]]:
    """Stream grounded follow-up answers yielding {'type': 'token'|'meta', 'content': ...}."""
    rag_block = format_citations_for_prompt(citations)
    compact_fin = {
        "customer_price_inr": finance.get("customer_price_inr"),
        "net_selling_price_inr": finance.get("net_selling_price_inr"),
        "output_gst_per_unit_inr": finance.get("output_gst_per_unit_inr"),
        "gross_margin_pct": finance.get("gross_margin_pct"),
        "contribution_after_acquisition_inr": finance.get("contribution_after_acquisition_inr"),
        "break_even_units_incl_acquisition": finance.get("break_even_units_incl_acquisition"),
        "initial_launch_expenditure_inr": finance.get("initial_launch_expenditure_inr"),
        "base_year1_revenue_ex_gst_inr": finance.get("scenarios", {}).get("base", {}).get("year1_revenue_ex_gst_inr"),
        "base_year1_operating_profit_inr": finance.get("scenarios", {}).get("base", {}).get("year1_operating_profit_inr"),
    }

    system_msg = (
        "You are BizPilot AI answering a founder's follow-up question about their saved launch plan. "
        "Be concise, practical, and grounded. Cite retrieved sources inline as [S1], [S2], etc. "
        "Never invent rupee numbers — reference only the verified Python financials (and any What-If recalculation) below."
    )
    what_if_block = ""
    if what_if:
        what_if_block = (
            f"\n\n=== DETERMINISTIC WHAT-IF RECALCULATION ({', '.join(what_if['detected_changes'])}) ===\n"
            + json.dumps(what_if["comparison"], indent=2, ensure_ascii=False)
        )

    context_msg = (
        f"Project: {project.get('title')} ({project.get('category')} in {project.get('location')}, Budget ₹{project.get('budget_inr')})\n"
        f"Verified Python Financials: {json.dumps(compact_fin)}\n"
        f"Executive Summary: {strategy.get('executive_summary', '')}"
        f"{what_if_block}\n\n"
        f"Retrieved Sources for this question:\n{rag_block}"
    )

    # 1. Primary: Google Gemini streaming
    if _has_valid_gemini_key():
        try:
            client = genai.Client(api_key=GEMINI_API_KEY)
            prompt = f"{context_msg}\n\nFounder Question: {question}"
            yield {"type": "meta", "content": f"gemini:{GEMINI_MODEL}"}
            for chunk in client.models.generate_content_stream(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system_msg, temperature=0.35),
            ):
                if chunk.text:
                    yield {"type": "token", "content": chunk.text}
            return
        except Exception:
            pass

    # 2. Fallback: Local Ollama streaming
    try:
        messages = [{"role": "system", "content": system_msg + "\n\n" + context_msg}]
        for h in (history or [])[-6:]:
            if h.get("role") in {"user", "assistant"}:
                messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": question})

        with httpx.Client(timeout=90.0) as client:
            with client.stream(
                "POST",
                f"{OLLAMA_BASE_URL}/api/chat",
                json={"model": OLLAMA_MODEL, "stream": True, "messages": messages},
            ) as resp:
                resp.raise_for_status()
                yield {"type": "meta", "content": f"ollama:{OLLAMA_MODEL}"}
                for line in resp.iter_lines():
                    if not line:
                        continue
                    data = json.loads(line)
                    tok = data.get("message", {}).get("content", "")
                    if tok:
                        yield {"type": "token", "content": tok}
                return
    except Exception:
        pass

    # 3. Safe offline fallback
    yield {"type": "meta", "content": "deterministic_fallback"}
    top_refs = " ".join(f"[{c['citation_id']}] {c['text'][:180]}..." for c in citations[:3])
    if what_if:
        w = what_if["comparison"]["what_if"]
        o = what_if["comparison"]["original"]
        yield {
            "type": "token",
            "content": (
                f"**What-If Recalculation ({', '.join(what_if['detected_changes'])})**\n\n"
                f"- **Net Price (ex-GST):** ₹{o['net_selling_price_inr']} → ₹{w['net_selling_price_inr']}\n"
                f"- **Break-Even:** {o['break_even_units_incl_acquisition']} → {w['break_even_units_incl_acquisition']} units/mo\n"
                f"- **Base Year-1 Rev (ex-GST):** ₹{o['base_year1_revenue_ex_gst_inr']:,.0f} → ₹{w['base_year1_revenue_ex_gst_inr']:,.0f}\n"
                f"- **Base Year-1 Op. Profit:** ₹{o['base_year1_operating_profit_inr']:,.0f} → ₹{w['base_year1_operating_profit_inr']:,.0f}\n\n"
                f"Retrieved sources: {top_refs}"
            ),
        }
        return

    yield {
        "type": "token",
        "content": (
            f"Based on your saved financials (Net price ₹{compact_fin['net_selling_price_inr']} ex-GST, "
            f"Gross margin {compact_fin['gross_margin_pct']}%, Break-even {compact_fin['break_even_units_incl_acquisition']} units/mo) "
            f"and retrieved sources:\n\n{top_refs}\n\n"
            "*(Configure GEMINI_API_KEY in `.env` or start local Ollama for full conversational synthesis.)*"
        ),
    }
