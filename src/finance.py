"""Stage 4 (Corrected): Deterministic Financial Estimation Engine for BizPilot AI.

100% pure-Python financial calculations using Decimal arithmetic (ROUND_HALF_UP)
for currency precision. The LLM ONLY explains these outputs — never computes or
modifies them.

Disclosures:
- This is a simplified startup financial ESTIMATION engine, NOT a statutory
  accounting, audit, GST return, or income tax compliance system.
- Preset category/platform values are 'estimated_model_assumption', NOT verified
  industry benchmarks.
- Income tax is intentionally excluded from operating profit.
"""

from __future__ import annotations

import json
import math
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

# ---------------------------------------------------------------------------
# Decimal / Rounding / Validation Helpers
# ---------------------------------------------------------------------------
_Q_MONEY = Decimal("0.01")
_Q_PCT = Decimal("0.01")
_HUNDRED = Decimal("100")
_ZERO = Decimal("0")
_ONE = Decimal("1")


def _d(val: Any, name: str = "value") -> Decimal:
    """Convert numeric input to finite Decimal or raise descriptive ValueError."""
    if val is None or isinstance(val, bool):
        raise ValueError(f"Invalid numeric value for '{name}': {val!r}")
    try:
        dec = Decimal(str(val))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Cannot convert '{name}' ({val!r}) to number.") from exc
    if not dec.is_finite():
        raise ValueError(f"'{name}' must be a finite number (got {val!r}).")
    return dec


def _money(val: Decimal) -> Decimal:
    return val.quantize(_Q_MONEY, rounding=ROUND_HALF_UP)


def _f(val: Decimal | None, q: Decimal = _Q_MONEY) -> float | None:
    if val is None or not val.is_finite():
        return None
    return float(val.quantize(q, rounding=ROUND_HALF_UP))


def _validate_non_negative(val: Decimal, name: str) -> Decimal:
    if val < _ZERO:
        raise ValueError(f"'{name}' cannot be negative (got {val}).")
    return val


def _validate_positive(val: Decimal, name: str) -> Decimal:
    if val <= _ZERO:
        raise ValueError(f"'{name}' must be greater than zero (got {val}).")
    return val


def _validate_pct(val: Decimal, name: str, max_pct: Decimal = _HUNDRED) -> Decimal:
    if val < _ZERO or val > max_pct:
        raise ValueError(f"'{name}' must be between 0 and {max_pct}% (got {val}%).")
    return val


def _sanitize_json(obj: Any) -> Any:
    """Guarantee zero NaN / Infinity values anywhere in JSON payload."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, dict):
        return {k: _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_json(v) for v in obj]
    return obj


# ---------------------------------------------------------------------------
# Public Helper: Pure CAC Formula (Part 3 & Test 6)
# ---------------------------------------------------------------------------
def calculate_cac(
    acquisition_marketing_spend_inr: float,
    new_customers_acquired: int | float,
) -> float | None:
    """CAC = acquisition_marketing_spend / new_customers_acquired."""
    spend = _validate_non_negative(_d(acquisition_marketing_spend_inr, "acquisition_marketing_spend_inr"), "acquisition_marketing_spend_inr")
    customers = _validate_non_negative(_d(new_customers_acquired, "new_customers_acquired"), "new_customers_acquired")
    if customers == _ZERO:
        return None
    return _f(spend / customers)


# ---------------------------------------------------------------------------
# Category & Platform Presets (ALL tagged estimated_model_assumption)
# ---------------------------------------------------------------------------
_CATEGORY_PRESETS: dict[str, dict[str, Any]] = {
    "beauty": {
        "label": "Beauty / Skincare / Personal Care",
        "default_price_inr": Decimal("699"),
        "cogs_pct": Decimal("24"),
        "packaging_inr": Decimal("42"),
        "shipping_inr": Decimal("65"),
        "fulfilment_inr": Decimal("0"),
        "return_rate_pct": Decimal("5"),
        "return_handling_cost_inr": Decimal("110"),
        "default_cac_inr": Decimal("190"),
        "new_customer_pct": Decimal("70"),
        "repeat_acq_cost_inr": Decimal("20"),
        "initial_monthly_orders": 55,
        "monthly_growth_rate_pct": Decimal("18"),
        "gst_rate_pct": Decimal("18"),
        "input_gst_rate_pct": Decimal("18"),
        "purchase_frequency_per_year": Decimal("3.0"),
        "avg_lifespan_years": Decimal("1.5"),
        "inventory_days": 30,
        "receivable_days": 5,
        "payable_days": 15,
        "compliance_note": "Verify GST applicability/HSN rate, MSME Udyam, and Drugs & Cosmetics Rules (OEM/labeling) with a CA or legal advisor.",
        # Exact allocation summing to 1.00 — keeps CapEx, launch expenses, marketing pool & reserve distinct
        "startup_split": {
            "inventory_initial_purchase_inr": Decimal("0.28"),
            "packaging_initial_purchase_inr": Decimal("0.09"),
            "website_setup_inr": Decimal("0.05"),
            "branding_setup_inr": Decimal("0.05"),
            "launch_compliance_costs_inr": Decimal("0.07"),
            "actual_capex_inr": Decimal("0.06"),
            "other_initial_launch_expenses_inr": Decimal("0.03"),
            "allocated_marketing_budget_inr": Decimal("0.24"),
            "working_capital_reserve_inr": Decimal("0.13"),
        },
    },
    "fashion": {
        "label": "Fashion / Apparel / Accessories",
        "default_price_inr": Decimal("1199"),
        "cogs_pct": Decimal("32"),
        "packaging_inr": Decimal("45"),
        "shipping_inr": Decimal("75"),
        "fulfilment_inr": Decimal("0"),
        "return_rate_pct": Decimal("12"),
        "return_handling_cost_inr": Decimal("140"),
        "default_cac_inr": Decimal("240"),
        "new_customer_pct": Decimal("68"),
        "repeat_acq_cost_inr": Decimal("25"),
        "initial_monthly_orders": 45,
        "monthly_growth_rate_pct": Decimal("16"),
        "gst_rate_pct": Decimal("12"),
        "input_gst_rate_pct": Decimal("12"),
        "purchase_frequency_per_year": Decimal("2.2"),
        "avg_lifespan_years": Decimal("1.8"),
        "inventory_days": 45,
        "receivable_days": 7,
        "payable_days": 15,
        "compliance_note": "Verify GST apparel slab rate (value-dependent), MSME Udyam, and labeling/returns policy with a professional.",
        "startup_split": {
            "inventory_initial_purchase_inr": Decimal("0.33"),
            "packaging_initial_purchase_inr": Decimal("0.06"),
            "website_setup_inr": Decimal("0.05"),
            "branding_setup_inr": Decimal("0.05"),
            "launch_compliance_costs_inr": Decimal("0.05"),
            "actual_capex_inr": Decimal("0.06"),
            "other_initial_launch_expenses_inr": Decimal("0.03"),
            "allocated_marketing_budget_inr": Decimal("0.24"),
            "working_capital_reserve_inr": Decimal("0.13"),
        },
    },
    "food": {
        "label": "Food / Cloud Kitchen / Beverage",
        "default_price_inr": Decimal("320"),
        "cogs_pct": Decimal("34"),
        "packaging_inr": Decimal("28"),
        "shipping_inr": Decimal("20"),
        "fulfilment_inr": Decimal("0"),
        "return_rate_pct": Decimal("2"),
        "return_handling_cost_inr": Decimal("180"),
        "default_cac_inr": Decimal("75"),
        "new_customer_pct": Decimal("50"),
        "repeat_acq_cost_inr": Decimal("10"),
        "initial_monthly_orders": 240,
        "monthly_growth_rate_pct": Decimal("15"),
        "gst_rate_pct": Decimal("5"),
        "input_gst_rate_pct": Decimal("12"),
        "purchase_frequency_per_year": Decimal("8.0"),
        "avg_lifespan_years": Decimal("1.2"),
        "inventory_days": 7,
        "receivable_days": 7,
        "payable_days": 7,
        "compliance_note": "Verify FSSAI registration/license, GST rate (5% restaurant rules restrict ITC), and local health/fire licenses.",
        "startup_split": {
            "inventory_initial_purchase_inr": Decimal("0.14"),
            "packaging_initial_purchase_inr": Decimal("0.06"),
            "website_setup_inr": Decimal("0.03"),
            "branding_setup_inr": Decimal("0.04"),
            "launch_compliance_costs_inr": Decimal("0.10"),
            "actual_capex_inr": Decimal("0.20"),
            "other_initial_launch_expenses_inr": Decimal("0.04"),
            "allocated_marketing_budget_inr": Decimal("0.20"),
            "working_capital_reserve_inr": Decimal("0.19"),
        },
    },
    "saas": {
        "label": "SaaS / Software / Digital Product",
        "default_price_inr": Decimal("999"),
        "cogs_pct": Decimal("8"),
        "packaging_inr": Decimal("0"),
        "shipping_inr": Decimal("0"),
        "fulfilment_inr": Decimal("0"),
        "return_rate_pct": Decimal("1"),
        "return_handling_cost_inr": Decimal("50"),
        "default_cac_inr": Decimal("320"),
        "new_customer_pct": Decimal("40"),
        "repeat_acq_cost_inr": Decimal("15"),
        "initial_monthly_orders": 35,
        "monthly_growth_rate_pct": Decimal("22"),
        "gst_rate_pct": Decimal("18"),
        "input_gst_rate_pct": Decimal("18"),
        "purchase_frequency_per_year": Decimal("10.0"),
        "avg_lifespan_years": Decimal("1.5"),
        "inventory_days": 0,
        "receivable_days": 7,
        "payable_days": 15,
        "compliance_note": "Verify GST on software/digital services, entity incorporation, privacy policy, and terms of service.",
        "startup_split": {
            "inventory_initial_purchase_inr": Decimal("0.00"),
            "packaging_initial_purchase_inr": Decimal("0.00"),
            "website_setup_inr": Decimal("0.12"),
            "branding_setup_inr": Decimal("0.08"),
            "launch_compliance_costs_inr": Decimal("0.07"),
            "actual_capex_inr": Decimal("0.10"),
            "other_initial_launch_expenses_inr": Decimal("0.22"),
            "allocated_marketing_budget_inr": Decimal("0.28"),
            "working_capital_reserve_inr": Decimal("0.13"),
        },
    },
    "general": {
        "label": "General Retail / D2C Product",
        "archetype": "physical_d2c",
        "unit_label": "orders",
        "default_price_inr": Decimal("799"),
        "cogs_pct": Decimal("33"),
        "packaging_inr": Decimal("35"),
        "shipping_inr": Decimal("65"),
        "fulfilment_inr": Decimal("0"),
        "return_rate_pct": Decimal("5"),
        "return_handling_cost_inr": Decimal("110"),
        "default_cac_inr": Decimal("180"),
        "new_customer_pct": Decimal("70"),
        "repeat_acq_cost_inr": Decimal("15"),
        "initial_monthly_orders": 50,
        "monthly_growth_rate_pct": Decimal("15"),
        "gst_rate_pct": Decimal("18"),
        "input_gst_rate_pct": Decimal("18"),
        "purchase_frequency_per_year": Decimal("2.5"),
        "avg_lifespan_years": Decimal("1.5"),
        "inventory_days": 30,
        "receivable_days": 7,
        "payable_days": 15,
        "compliance_note": "Verify GST registration threshold, HSN tax rate, and MSME Udyam registration with a CA.",
        "startup_split": {
            "inventory_initial_purchase_inr": Decimal("0.30"),
            "packaging_initial_purchase_inr": Decimal("0.07"),
            "website_setup_inr": Decimal("0.05"),
            "branding_setup_inr": Decimal("0.05"),
            "launch_compliance_costs_inr": Decimal("0.07"),
            "actual_capex_inr": Decimal("0.05"),
            "other_initial_launch_expenses_inr": Decimal("0.03"),
            "allocated_marketing_budget_inr": Decimal("0.24"),
            "working_capital_reserve_inr": Decimal("0.14"),
        },
    },
    "service_agency": {
        "label": "Service Agency / B2B Consulting / Studio",
        "archetype": "service_agency",
        "unit_label": "client retainers",
        "default_price_inr": Decimal("25000"),
        "cogs_pct": Decimal("30"),  # Freelancer / creator / contractor payout share
        "packaging_inr": Decimal("0"),
        "shipping_inr": Decimal("0"),
        "fulfilment_inr": Decimal("0"),
        "return_rate_pct": Decimal("0"),
        "return_handling_cost_inr": Decimal("0"),
        "default_cac_inr": Decimal("4500"),  # Outbound sales, portfolio pitch & lead-gen CAC per client
        "new_customer_pct": Decimal("40"),
        "repeat_acq_cost_inr": Decimal("500"),  # Account management / upsell cost
        "initial_monthly_orders": 4,  # 4 active client retainers in Month 1
        "monthly_growth_rate_pct": Decimal("14"),
        "gst_rate_pct": Decimal("18"),
        "input_gst_rate_pct": Decimal("18"),
        "purchase_frequency_per_year": Decimal("6.0"),
        "avg_lifespan_years": Decimal("1.5"),
        "inventory_days": 0,
        "receivable_days": 15,  # B2B invoice / TDS settlement cycle
        "payable_days": 15,
        "compliance_note": "Verify GST on services (18%, ₹20L threshold), TDS (194C/194J) cashflow impact, and written client/creator SoW contracts.",
        "startup_split": {
            "inventory_initial_purchase_inr": Decimal("0.00"),
            "packaging_initial_purchase_inr": Decimal("0.00"),
            "website_setup_inr": Decimal("0.14"),       # Portfolio site, deck & media kit
            "branding_setup_inr": Decimal("0.10"),      # Agency identity & case studies
            "launch_compliance_costs_inr": Decimal("0.08"),  # MSME Udyam, contracts, GST/legal
            "actual_capex_inr": Decimal("0.12"),        # Laptop/camera/mic gear
            "other_initial_launch_expenses_inr": Decimal("0.08"),  # Creator roster seeding / pilot shoots
            "allocated_marketing_budget_inr": Decimal("0.28"),     # LinkedIn/cold outreach & lead-gen
            "working_capital_reserve_inr": Decimal("0.20"),        # Creator payout float buffer
        },
    },
    "local_service": {
        "label": "Local Service / Coaching / Clinic / Salon",
        "archetype": "local_service",
        "unit_label": "bookings",
        "default_price_inr": Decimal("1500"),
        "cogs_pct": Decimal("20"),  # Consumables / materials / trainer share
        "packaging_inr": Decimal("0"),
        "shipping_inr": Decimal("0"),
        "fulfilment_inr": Decimal("0"),
        "return_rate_pct": Decimal("1"),
        "return_handling_cost_inr": Decimal("100"),
        "default_cac_inr": Decimal("280"),
        "new_customer_pct": Decimal("50"),
        "repeat_acq_cost_inr": Decimal("40"),
        "initial_monthly_orders": 45,
        "monthly_growth_rate_pct": Decimal("12"),
        "gst_rate_pct": Decimal("18"),
        "input_gst_rate_pct": Decimal("18"),
        "purchase_frequency_per_year": Decimal("5.0"),
        "avg_lifespan_years": Decimal("1.5"),
        "inventory_days": 7,
        "receivable_days": 2,
        "payable_days": 10,
        "compliance_note": "Verify local shop/trade license, GST service threshold, and service staff agreements.",
        "startup_split": {
            "inventory_initial_purchase_inr": Decimal("0.08"),
            "packaging_initial_purchase_inr": Decimal("0.00"),
            "website_setup_inr": Decimal("0.08"),
            "branding_setup_inr": Decimal("0.08"),
            "launch_compliance_costs_inr": Decimal("0.08"),
            "actual_capex_inr": Decimal("0.28"),
            "other_initial_launch_expenses_inr": Decimal("0.06"),
            "allocated_marketing_budget_inr": Decimal("0.18"),
            "working_capital_reserve_inr": Decimal("0.16"),
        },
    },
}

_PLATFORM_PROFILES: dict[str, dict[str, Any]] = {
    "instagram_d2c": {
        "label": "Instagram / D2C Website",
        "platform_fee_pct": Decimal("0"),
        "platform_fee_fixed_inr": Decimal("0"),
        "payment_gateway_fee_pct": Decimal("2.5"),
        "platform_fee_includes_gateway": False,
        "platform_fee_base": "customer_price",
        "shipping_multiplier": Decimal("1.0"),
        "fixed_breakdown": {
            "salaries_inr": Decimal("0"),
            "rent_inr": Decimal("0"),
            "software_subscriptions_inr": Decimal("3500"),
            "utilities_inr": Decimal("1500"),
            "professional_fees_inr": Decimal("1500"),
            "other_recurring_expenses_inr": Decimal("0"),
        },
    },
    "marketplace": {
        "label": "Marketplace (Amazon / Flipkart)",
        "platform_fee_pct": Decimal("15"),
        "platform_fee_fixed_inr": Decimal("35"),
        "payment_gateway_fee_pct": Decimal("0"),
        "platform_fee_includes_gateway": True,
        "platform_fee_base": "customer_price",
        "shipping_multiplier": Decimal("1.15"),
        "fixed_breakdown": {
            "salaries_inr": Decimal("0"),
            "rent_inr": Decimal("0"),
            "software_subscriptions_inr": Decimal("2500"),
            "utilities_inr": Decimal("1500"),
            "professional_fees_inr": Decimal("1500"),
            "other_recurring_expenses_inr": Decimal("0"),
        },
    },
    "food_aggregator": {
        "label": "Food Aggregator (Zomato / Swiggy)",
        "platform_fee_pct": Decimal("22"),
        "platform_fee_fixed_inr": Decimal("0"),
        "payment_gateway_fee_pct": Decimal("0"),
        "platform_fee_includes_gateway": True,
        "platform_fee_base": "customer_price",
        "shipping_multiplier": Decimal("0.8"),
        "fixed_breakdown": {
            "salaries_inr": Decimal("8000"),
            "rent_inr": Decimal("12000"),
            "software_subscriptions_inr": Decimal("1500"),
            "utilities_inr": Decimal("3000"),
            "professional_fees_inr": Decimal("1500"),
            "other_recurring_expenses_inr": Decimal("0"),
        },
    },
    "offline": {
        "label": "Offline Store / Stall",
        "platform_fee_pct": Decimal("0"),
        "platform_fee_fixed_inr": Decimal("0"),
        "payment_gateway_fee_pct": Decimal("1.5"),
        "platform_fee_includes_gateway": False,
        "platform_fee_base": "customer_price",
        "shipping_multiplier": Decimal("0.15"),
        "fixed_breakdown": {
            "salaries_inr": Decimal("10000"),
            "rent_inr": Decimal("18000"),
            "software_subscriptions_inr": Decimal("1000"),
            "utilities_inr": Decimal("4000"),
            "professional_fees_inr": Decimal("1500"),
            "other_recurring_expenses_inr": Decimal("500"),
        },
    },
    "hybrid": {
        "label": "Hybrid (Online + Offline)",
        "platform_fee_pct": Decimal("6"),
        "platform_fee_fixed_inr": Decimal("0"),
        "payment_gateway_fee_pct": Decimal("2.0"),
        "platform_fee_includes_gateway": False,
        "platform_fee_base": "customer_price",
        "shipping_multiplier": Decimal("0.7"),
        "fixed_breakdown": {
            "salaries_inr": Decimal("6000"),
            "rent_inr": Decimal("10000"),
            "software_subscriptions_inr": Decimal("2500"),
            "utilities_inr": Decimal("2000"),
            "professional_fees_inr": Decimal("1500"),
            "other_recurring_expenses_inr": Decimal("0"),
        },
    },
}

_DEFAULT_SCENARIO_MULTIPLIERS: dict[str, dict[str, Decimal]] = {
    "conservative": {
        "orders_mult": Decimal("0.70"),
        "growth_mult": Decimal("0.65"),
        "cac_mult": Decimal("1.25"),
        "cogs_mult": Decimal("1.08"),
        "return_rate_mult": Decimal("1.25"),
    },
    "base": {
        "orders_mult": Decimal("1.00"),
        "growth_mult": Decimal("1.00"),
        "cac_mult": Decimal("1.00"),
        "cogs_mult": Decimal("1.00"),
        "return_rate_mult": Decimal("1.00"),
    },
    "optimistic": {
        "orders_mult": Decimal("1.30"),
        "growth_mult": Decimal("1.25"),
        "cac_mult": Decimal("0.85"),
        "cogs_mult": Decimal("0.94"),
        "return_rate_mult": Decimal("0.85"),
    },
}

_ALLOC_LABELS = {
    "inventory_initial_purchase_inr": "Initial Inventory Purchase",
    "packaging_initial_purchase_inr": "Initial Packaging Purchase",
    "website_setup_inr": "Website / Storefront Setup",
    "branding_setup_inr": "Branding & Creative Setup",
    "launch_compliance_costs_inr": "Launch Compliance & Registrations",
    "actual_capex_inr": "Actual Capital Expenditure (Equipment/Assets)",
    "other_initial_launch_expenses_inr": "Other Initial Launch Expenses",
    "allocated_marketing_budget_inr": "Allocated Marketing Budget (Unspent Pool)",
    "working_capital_reserve_inr": "Working Capital Reserve (Buffer)",
}


_BUSINESS_MODEL_MAP: dict[str, str] = {
    "physical_d2c": "general",
    "service_agency": "service_agency",
    "food_hospitality": "food",
    "saas_digital": "saas",
    "local_service": "local_service",
}


def _resolve_category_key(category: str, idea: str = "", business_model: str = "auto") -> str:
    bm = (business_model or "auto").strip().lower()
    if bm != "auto" and bm in _BUSINESS_MODEL_MAP:
        # Preserve specific physical sub-presets (beauty/fashion) when physical_d2c is chosen
        if bm == "physical_d2c":
            txt = f"{category} {idea}".lower()
            if any(k in txt for k in ["skincare", "skin care", "cosmetic", "beauty", "makeup", "hair", "serum", "perfume", "soap"]):
                return "beauty"
            if any(k in txt for k in ["fashion", "clothing", "apparel", "garment", "streetwear", "ethnic", "boutique", "footwear", "shoes"]):
                return "fashion"
        return _BUSINESS_MODEL_MAP[bm]

    txt = f"{category} {idea}".lower()
    if any(k in txt for k in [
        "agency", "influencer", "marketing agency", "ad agency", "smma", "consulting",
        "consultancy", "freelance", "studio", "pr ", "public relations", "talent management",
        "content creation", "video production", "event management", "interior design", "b2b service",
        "photography", "videography", "wedding planner", "podcast", "brokerage", "real estate",
        "legal", "accounting", "architecture", "recruitment", "staffing",
    ]):
        return "service_agency"
    if any(k in txt for k in [
        "coaching", "tuition", "tutor", "academy", "fitness", "gym", "yoga", "clinic",
        "repair", "photography service", "catering service", "coworking", "salon",
        "pet grooming", "veterinary", "laundry", "car wash", "diagnostics", "solar install",
    ]):
        return "local_service"
    if any(k in txt for k in ["skincare", "skin care", "cosmetic", "beauty", "makeup", "hair", "serum", "perfume", "soap", "ayurved"]):
        return "beauty"
    if any(k in txt for k in ["fashion", "clothing", "apparel", "garment", "streetwear", "ethnic", "boutique", "footwear", "shoes", "jewel"]):
        return "fashion"
    if any(k in txt for k in ["food", "cloud kitchen", "kitchen", "restaurant", "cafe", "bakery", "tiffin", "catering", "beverage", "meal", "snack", "sweet"]):
        return "food"
    if any(k in txt for k in ["saas", "software", "app", "digital", "platform", "ai tool", "subscription", "course", "newsletter", "edtech"]):
        return "saas"
    return "general"


def _resolve_platform_key(platform: str, cat_key: str) -> str:
    p = (platform or "").lower()
    if any(k in p for k in ["zomato", "swiggy", "aggregator", "food delivery"]):
        return "food_aggregator"
    if any(k in p for k in ["amazon", "flipkart", "myntra", "nykaa", "marketplace"]):
        return "marketplace"
    if any(k in p for k in ["hybrid", "both", "online + offline", "omnichannel"]):
        return "hybrid"
    if any(k in p for k in ["offline", "store", "shop", "retail", "kiosk", "stall", "pop-up"]):
        return "offline"
    if cat_key == "food" and not any(k in p for k in ["instagram", "d2c", "website"]):
        return "food_aggregator"
    return "instagram_d2c"


def _allocate_startup_budget(
    budget: Decimal,
    preset_split: dict[str, Decimal],
    custom_allocation: dict[str, float] | None = None,
    capex_breakdown: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Allocate total startup budget with exact Decimal sum validation."""
    alloc_map: dict[str, Decimal] = {}
    tag = "estimated_model_assumption"

    if custom_allocation is not None:
        tag = "user_provided_input"
        total_custom = _ZERO
        for key in _ALLOC_LABELS:
            raw_v = custom_allocation.get(key, 0.0)
            amt = _money(_validate_non_negative(_d(raw_v, f"custom_startup_allocation.{key}"), key))
            alloc_map[key] = amt
            total_custom += amt
        if abs(total_custom - _money(budget)) > Decimal("0.01"):
            raise ValueError(
                f"custom_startup_allocation sum (₹{total_custom:,.2f}) must equal total startup budget (₹{_money(budget):,.2f})."
            )
    else:
        keys = list(preset_split.keys())
        running = _ZERO
        for i, key in enumerate(keys):
            if i == len(keys) - 1:
                amt = _money(budget - running)
            else:
                amt = _money(budget * preset_split[key])
                running += amt
            alloc_map[key] = amt

    # Optional explicit CapEx asset breakdown (machinery, equipment, furniture, computers, other)
    capex_detail = None
    if capex_breakdown is not None:
        capex_keys = ["machinery_inr", "equipment_inr", "furniture_inr", "computers_inr", "other_long_term_assets_inr"]
        capex_detail = {k: _money(_validate_non_negative(_d(capex_breakdown.get(k, 0.0), k), k)) for k in capex_keys}
        alloc_map["actual_capex_inr"] = sum(capex_detail.values(), _ZERO)
        if custom_allocation is None:
            # Rebalance working capital reserve to preserve exact total budget
            others = sum(v for k, v in alloc_map.items() if k != "working_capital_reserve_inr")
            if others > _money(budget):
                raise ValueError("capex_breakdown exceeds remaining startup budget.")
            alloc_map["working_capital_reserve_inr"] = _money(budget - others)

    sum_check = sum(alloc_map.values(), _ZERO)
    if sum_check != _money(budget):
        raise ValueError(f"Internal budget allocation mismatch: {sum_check} != {_money(budget)}")

    initial_launch_exp = _money(
        alloc_map["inventory_initial_purchase_inr"]
        + alloc_map["packaging_initial_purchase_inr"]
        + alloc_map["website_setup_inr"]
        + alloc_map["branding_setup_inr"]
        + alloc_map["launch_compliance_costs_inr"]
        + alloc_map["actual_capex_inr"]
        + alloc_map["other_initial_launch_expenses_inr"]
    )
    marketing_pool = alloc_map["allocated_marketing_budget_inr"]
    working_capital_reserve = alloc_map["working_capital_reserve_inr"]

    items = [
        {
            "key": k,
            "category": _ALLOC_LABELS[k],
            "share_pct": _f((alloc_map[k] / budget) * _HUNDRED, Decimal("0.1")),
            "amount_inr": _f(alloc_map[k]),
            "included_in_initial_launch_expenditure": k not in {"allocated_marketing_budget_inr", "working_capital_reserve_inr"},
            "data_tag": tag,
        }
        for k in _ALLOC_LABELS
    ]

    return {
        "total_budget_inr": _f(budget),
        "sum_check_inr": _f(sum_check),
        "allocation_balanced": sum_check == _money(budget),
        "initial_launch_expenditure_inr": _f(initial_launch_exp),
        "actual_capex_inr": _f(alloc_map["actual_capex_inr"]),
        "capex_breakdown": {k: _f(v) for k, v in capex_detail.items()} if capex_detail else None,
        "allocated_marketing_budget_inr": _f(marketing_pool),
        "working_capital_reserve_inr": _f(working_capital_reserve),
        "items": items,
        "_dec": {
            "initial_launch_expenditure": initial_launch_exp,
            "actual_capex": alloc_map["actual_capex_inr"],
            "inventory_initial": alloc_map["inventory_initial_purchase_inr"],
            "marketing_pool": marketing_pool,
            "working_capital_reserve": working_capital_reserve,
        },
    }


def _compute_unit_block(
    *,
    net_price: Decimal,
    customer_price: Decimal,
    output_gst: Decimal,
    gst_rate: Decimal,
    cogs: Decimal,
    packaging: Decimal,
    shipping: Decimal,
    platform_fee_pct: Decimal,
    platform_fee_fixed: Decimal,
    platform_fee_base: str,
    platform_fee_includes_gateway: bool,
    payment_gateway_fee_pct: Decimal,
    payment_gateway_fee_fixed: Decimal,
    fulfilment_fee: Decimal,
    return_rate_pct: Decimal,
    return_handling_cost: Decimal,
    expected_return_cost_override: Decimal | None,
    other_var_cost: Decimal,
    new_customer_pct: Decimal,
    new_customer_cac: Decimal,
    repeat_acq_cost: Decimal,
) -> dict[str, Decimal]:
    """Compute exact unit economics & blended acquisition cost using Decimal."""
    fee_base_amt = customer_price if platform_fee_base == "customer_price" else net_price
    platform_fee = _money((fee_base_amt * platform_fee_pct / _HUNDRED) + platform_fee_fixed)

    if platform_fee_includes_gateway:
        gateway_fee = _ZERO
    else:
        gateway_fee = _money((customer_price * payment_gateway_fee_pct / _HUNDRED) + payment_gateway_fee_fixed)

    if expected_return_cost_override is not None:
        exp_return_cost = _money(expected_return_cost_override)
    else:
        exp_return_cost = _money((return_rate_pct / _HUNDRED) * return_handling_cost)

    variable_cost = _money(
        cogs + packaging + shipping + platform_fee + gateway_fee + fulfilment_fee + exp_return_cost + other_var_cost
    )
    gross_profit = _money(net_price - cogs)
    gross_margin_pct = (gross_profit / net_price) * _HUNDRED

    contrib_ex_cac = _money(net_price - variable_cost)
    contrib_margin_pct = (contrib_ex_cac / net_price) * _HUNDRED

    new_pct_frac = new_customer_pct / _HUNDRED
    repeat_pct_frac = _ONE - new_pct_frac
    expected_cac_per_order = _money((new_pct_frac * new_customer_cac) + (repeat_pct_frac * repeat_acq_cost))

    contrib_after_acq = _money(contrib_ex_cac - expected_cac_per_order)
    contrib_after_acq_margin_pct = (contrib_after_acq / net_price) * _HUNDRED

    return {
        "customer_price": customer_price,
        "net_price": net_price,
        "output_gst": output_gst,
        "gst_rate": gst_rate,
        "cogs": cogs,
        "packaging": packaging,
        "shipping": shipping,
        "platform_fee": platform_fee,
        "gateway_fee": gateway_fee,
        "fulfilment_fee": fulfilment_fee,
        "expected_return_cost": exp_return_cost,
        "other_var_cost": other_var_cost,
        "variable_cost": variable_cost,
        "gross_profit": gross_profit,
        "gross_margin_pct": gross_margin_pct,
        "contrib_ex_cac": contrib_ex_cac,
        "contrib_margin_pct": contrib_margin_pct,
        "expected_cac_per_order": expected_cac_per_order,
        "contrib_after_acq": contrib_after_acq,
        "contrib_after_acq_margin_pct": contrib_after_acq_margin_pct,
        "new_customer_cac": new_customer_cac,
        "new_customer_pct": new_customer_pct,
        "repeat_customer_pct": repeat_pct_frac * _HUNDRED,
        "repeat_acq_cost": repeat_acq_cost,
    }


def _break_even_units(fixed_cost: Decimal, unit_contribution: Decimal) -> int | None:
    if fixed_cost == _ZERO:
        return 0
    if unit_contribution <= _ZERO:
        return None
    return int(math.ceil(fixed_cost / unit_contribution))


def _project_12_months_scenario(
    *,
    budget: Decimal,
    initial_launch_exp: Decimal,
    marketing_pool: Decimal,
    unit: dict[str, Decimal],
    fixed_monthly: Decimal,
    base_orders: int,
    growth_rate_pct: Decimal,
    monthly_ad_budget_override: Decimal | None,
    gst_registered: bool,
    input_gst_rate_pct: Decimal,
    itc_eligible_pct: Decimal,
    collection_delay_days: Decimal,
    supplier_delay_days: Decimal,
    monthly_inventory_purchase_payments: Decimal | None,
    monthly_capex_payments: Decimal,
    monthly_loan_repayments: Decimal,
    monthly_tax_payments: Decimal | None,
    monthly_other_cash_outflows: Decimal,
    refunds_pct: Decimal,
    scenario_mults: dict[str, Decimal],
) -> dict[str, Any]:
    """Run corrected 12-month operating profit, GST ITC & cashflow projection."""
    eff_growth = (growth_rate_pct * scenario_mults["growth_mult"]) / _HUNDRED
    eff_new_cac = _money(unit["new_customer_cac"] * scenario_mults["cac_mult"])
    eff_cogs = _money(unit["cogs"] * scenario_mults["cogs_mult"])
    eff_var_cost = _money(unit["variable_cost"] - unit["cogs"] + eff_cogs)
    net_price = unit["net_price"]
    cust_price = unit["customer_price"]
    output_gst_unit = unit["output_gst"]
    new_pct_frac = unit["new_customer_pct"] / _HUNDRED

    # Opening cash = funds remaining after initial launch expenditure
    # (marketing pool + working capital reserve stay in bank initially)
    opening_cash = _money(budget - initial_launch_exp)
    marketing_remaining = _money(marketing_pool)
    cum_op_profit = _ZERO
    cum_op_cashflow = _ZERO

    # Payment timing buffers (continuous 30-day month lag model)
    col_months = float(collection_delay_days) / 30.0
    sup_months = float(supplier_delay_days) / 30.0
    cash_in_schedule = [Decimal("0")] * 18
    supplier_pay_schedule = [Decimal("0")] * 18

    def _schedule_payment(schedule: list[Decimal], month_idx: int, amount: Decimal, lag_months: float):
        base_lag = int(math.floor(lag_months))
        frac = Decimal(str(round(lag_months - base_lag, 6)))
        i1 = month_idx + base_lag
        i2 = i1 + 1
        if i1 < len(schedule):
            schedule[i1] += amount * (_ONE - frac)
        if i2 < len(schedule):
            schedule[i2] += amount * frac

    months = []
    first_profitable_month: int | None = None
    cum_op_be_month: int | None = None
    cash_payback_month: int | None = None
    marketing_exhausted_month: int | None = None
    total_rev = _ZERO
    total_op_profit = _ZERO
    total_marketing_spent = _ZERO
    total_net_gst_payable = _ZERO
    total_refunds = _ZERO

    for m_idx in range(12):
        m = m_idx + 1
        # Planned orders scale by scenario orders_mult & growth (never negative)
        raw_orders = max(0.0, float(base_orders) * float(scenario_mults["orders_mult"]) * ((1.0 + float(eff_growth)) ** m_idx))
        planned_total_orders = int(round(raw_orders))

        # Marketing spend strictly capped by allocated_marketing_budget (NO silent fallback!)
        if monthly_ad_budget_override is not None:
            # Explicit 0 stays 0 — NEVER uses `or`!
            planned_ad = _money(monthly_ad_budget_override)
        else:
            planned_ad = _money(marketing_pool / Decimal("12"))

        actual_ad = _money(min(planned_ad, marketing_remaining))
        if planned_ad > marketing_remaining and marketing_exhausted_month is None:
            marketing_exhausted_month = m
        marketing_remaining = _money(marketing_remaining - actual_ad)
        total_marketing_spent += actual_ad

        # Separate new-customer orders vs repeat-customer orders (Part 6)
        if monthly_ad_budget_override is not None and monthly_ad_budget_override == _ZERO:
            new_customers = 0
            # Keep organic/repeat portion rather than inventing paid customers
            repeat_orders = int(round(planned_total_orders * float(_ONE - new_pct_frac))) if planned_total_orders > 0 else 0
            total_orders = repeat_orders
        else:
            est_paid_new = int(actual_ad // eff_new_cac) if eff_new_cac > _ZERO and actual_ad > _ZERO else 0
            if monthly_ad_budget_override is not None:
                # User explicitly set ad spend; acquired customers follow spend / CAC
                new_customers = est_paid_new
                repeat_orders = int(round(planned_total_orders * float(_ONE - new_pct_frac)))
            else:
                # Default ramp respects both order trajectory & budget cap
                target_new = int(round(planned_total_orders * float(new_pct_frac)))
                new_customers = min(target_new, est_paid_new) if eff_new_cac > _ZERO else target_new
                repeat_orders = max(0, planned_total_orders - target_new)
            total_orders = new_customers + repeat_orders

        # Revenue ALWAYS excludes GST (Part 1 & Part 7)
        monthly_rev_ex_gst = _money(net_price * total_orders)
        monthly_collections_billed = _money(cust_price * total_orders)
        monthly_output_gst = _money(output_gst_unit * total_orders) if gst_registered else _ZERO

        monthly_cogs = _money(eff_cogs * total_orders)
        monthly_var_cost = _money(eff_var_cost * total_orders)
        monthly_contribution = _money(monthly_rev_ex_gst - monthly_var_cost)

        # Operating profit (Pre-interest, Pre-tax, Pre-depreciation)
        monthly_op_profit = _money(monthly_contribution - fixed_monthly - actual_ad)
        cum_op_profit = _money(cum_op_profit + monthly_op_profit)

        # Separate GST Input Tax Credit tracking (Part 8)
        if gst_registered and input_gst_rate_pct > _ZERO:
            eligible_purchase_base = monthly_var_cost + actual_ad
            gross_input_gst = _money(eligible_purchase_base * input_gst_rate_pct / _HUNDRED)
            eligible_input_gst = _money(gross_input_gst * itc_eligible_pct / _HUNDRED)
        else:
            gross_input_gst = _ZERO
            eligible_input_gst = _ZERO
        net_gst_payable = _money(max(_ZERO, monthly_output_gst - eligible_input_gst))
        excess_itc = _money(max(_ZERO, eligible_input_gst - monthly_output_gst))
        total_net_gst_payable += net_gst_payable

        # Separate Cashflow Tracking with Collection & Supplier Delays (Part 10)
        _schedule_payment(cash_in_schedule, m_idx, monthly_collections_billed, col_months)
        non_cogs_var_cash = _money(monthly_var_cost - monthly_cogs)
        inv_payment_base = (
            _money(monthly_inventory_purchase_payments)
            if monthly_inventory_purchase_payments is not None
            else monthly_cogs
        )
        _schedule_payment(supplier_pay_schedule, m_idx, inv_payment_base, sup_months)

        monthly_refunds = _money(monthly_collections_billed * refunds_pct / _HUNDRED)
        total_refunds += monthly_refunds
        cash_received = _money(cash_in_schedule[m_idx])
        supplier_paid = _money(supplier_pay_schedule[m_idx])
        tax_paid = _money(monthly_tax_payments) if monthly_tax_payments is not None else net_gst_payable

        cash_paid = _money(
            supplier_paid
            + non_cogs_var_cash
            + fixed_monthly
            + actual_ad
            + monthly_capex_payments
            + monthly_loan_repayments
            + tax_paid
            + monthly_refunds
            + monthly_other_cash_outflows
        )
        net_cashflow = _money(cash_received - cash_paid)
        closing_cash = _money(opening_cash + net_cashflow)
        operating_cash_only = _money(cash_received - (supplier_paid + non_cogs_var_cash + fixed_monthly + actual_ad + monthly_refunds + tax_paid))
        cum_op_cashflow = _money(cum_op_cashflow + operating_cash_only)

        if first_profitable_month is None and monthly_op_profit >= _ZERO:
            first_profitable_month = m
        if cum_op_be_month is None and (cum_op_profit - initial_launch_exp) >= _ZERO:
            cum_op_be_month = m
        if cash_payback_month is None and cum_op_cashflow >= initial_launch_exp:
            cash_payback_month = m

        total_rev += monthly_rev_ex_gst
        total_op_profit += monthly_op_profit

        months.append({
            "month": m,
            "label": f"M{m}",
            "new_customer_orders": new_customers,
            "repeat_customer_orders": repeat_orders,
            "units_sold": total_orders,
            "revenue_ex_gst_inr": _f(monthly_rev_ex_gst),
            "customer_collections_billed_incl_gst_inr": _f(monthly_collections_billed),
            "variable_cost_inr": _f(monthly_var_cost),
            "contribution_inr": _f(monthly_contribution),
            "fixed_cost_inr": _f(fixed_monthly),
            "ad_spend_inr": _f(actual_ad),
            "marketing_budget_remaining_inr": _f(marketing_remaining),
            "operating_profit_inr": _f(monthly_op_profit),
            "cumulative_operating_profit_inr": _f(cum_op_profit),
            "output_gst_inr": _f(monthly_output_gst),
            "eligible_input_gst_inr": _f(eligible_input_gst),
            "net_gst_payable_inr": _f(net_gst_payable),
            "excess_input_tax_credit_inr": _f(excess_itc),
            "cash_received_inr": _f(cash_received),
            "cash_paid_inr": _f(cash_paid),
            "refunds_inr": _f(monthly_refunds),
            "net_cashflow_inr": _f(net_cashflow),
            "opening_cash_inr": _f(opening_cash),
            "closing_cash_inr": _f(closing_cash),
            # Compatibility aliases
            "revenue_inr": _f(monthly_rev_ex_gst),
            "net_profit_inr": _f(monthly_op_profit),
            "cash_balance_inr": _f(closing_cash),
        })
        opening_cash = closing_cash

    return {
        "months": months,
        "year1_revenue_ex_gst_inr": _f(total_rev),
        "year1_operating_profit_inr": _f(total_op_profit),
        "year1_marketing_spend_inr": _f(total_marketing_spent),
        "marketing_budget_remaining_inr": _f(marketing_remaining),
        "marketing_exhausted_month": marketing_exhausted_month,
        "year1_net_gst_payable_inr": _f(total_net_gst_payable),
        "year1_refunds_inr": _f(total_refunds),
        "ending_cumulative_operating_profit_inr": months[-1]["cumulative_operating_profit_inr"],
        "ending_cash_inr": months[-1]["closing_cash_inr"],
        "first_profitable_month": first_profitable_month,
        "cumulative_operating_break_even_month": cum_op_be_month,
        "cash_investment_payback_month": cash_payback_month,
        "effective_new_cac_inr": _f(eff_new_cac),
        "effective_cogs_inr": _f(eff_cogs),
        "scenario_multipliers_assumption": {k: float(v) for k, v in scenario_mults.items()},
    }


def simulate_financials(
    *,
    category: str = "Skincare",
    platform: str = "Instagram",
    budget_inr: float = 200000.0,
    idea: str = "",
    business_model: str = "auto",
    benchmark_price_inr: float | None = None,
    # Part 1: GST
    selling_price_inr: float | None = None,
    gst_rate_pct: float | None = None,
    price_includes_gst: bool = True,
    gst_registered: bool = True,
    # Part 2: COGS & full variable cost breakdown
    cogs_per_unit_inr: float | None = None,
    cogs_pct: float | None = None,
    packaging_per_unit_inr: float | None = None,
    shipping_per_unit_inr: float | None = None,
    platform_fee_pct: float | None = None,
    platform_fee_fixed_inr: float | None = None,
    platform_fee_base: str | None = None,  # "net_selling_price" | "customer_price"
    platform_fee_includes_gateway: bool | None = None,
    payment_gateway_fee_pct: float | None = None,
    payment_gateway_fee_fixed_inr: float | None = None,
    fulfilment_fee_per_unit_inr: float | None = None,
    return_rate_pct: float | None = None,
    return_handling_cost_inr: float | None = None,
    expected_return_cost_per_unit_inr: float | None = None,
    other_variable_cost_per_unit_inr: float | None = None,
    # Part 3: CAC & Repeat
    estimated_new_customer_pct: float | None = None,
    estimated_cac_inr: float | None = None,
    repeat_order_acquisition_cost_inr: float | None = None,
    # Part 4: Startup allocation
    custom_startup_allocation: dict[str, float] | None = None,
    capex_breakdown: dict[str, float] | None = None,
    # Part 6 & 7: Operating expenses & marketing
    operating_expenses_breakdown: dict[str, float] | None = None,
    monthly_fixed_cost_inr: float | None = None,
    monthly_ad_spend_inr: float | None = None,
    allocated_marketing_budget_override_inr: float | None = None,
    initial_monthly_orders: int | None = None,
    monthly_growth_rate_pct: float | None = None,
    # Part 8: GST Input Tax Credit
    input_gst_rate_pct: float | None = None,
    input_tax_credit_eligible: bool = True,
    input_tax_credit_eligible_pct: float | None = None,
    # Part 9: Working Capital
    inventory_days: int | None = None,
    receivable_days: int | None = None,
    payable_days: int | None = None,
    # Part 10: Cashflow timing & extra outflows
    customer_payment_collection_delay_days: float | None = None,
    supplier_payment_delay_days: float | None = None,
    monthly_inventory_purchase_payments_inr: float | None = None,
    monthly_capex_payments_inr: float = 0.0,
    monthly_loan_repayments_inr: float = 0.0,
    monthly_tax_payments_inr: float | None = None,
    monthly_other_cash_outflows_inr: float = 0.0,
    refunds_pct: float | None = None,
    # Part 11: Customer lifetime & retention metrics
    purchase_frequency_per_year: float | None = None,
    average_customer_lifespan_years: float | None = None,
    retained_customers: int | None = None,
    eligible_previous_customers: int | None = None,
    # Part 12: Optional custom scenario multipliers
    custom_scenario_multipliers: dict[str, dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Run complete, validated, deterministic startup financial estimation."""
    # --- Strict Input Validation (Part 13) ---
    budget = _validate_positive(_d(budget_inr, "budget_inr"), "budget_inr")
    cat_key = _resolve_category_key(category, idea, business_model=business_model)
    plat_key = _resolve_platform_key(platform, cat_key)
    cat = _CATEGORY_PRESETS[cat_key]
    plat = _PLATFORM_PROFILES[plat_key]

    # Price resolution (explicit None checks — never `or`!)
    if selling_price_inr is not None:
        raw_price = _validate_positive(_d(selling_price_inr, "selling_price_inr"), "selling_price_inr")
        price_tag = "user_provided_input"
    elif benchmark_price_inr is not None:
        raw_price = _validate_positive(_d(benchmark_price_inr, "benchmark_price_inr"), "benchmark_price_inr")
        price_tag = "external_benchmark"
    else:
        raw_price = cat["default_price_inr"]
        price_tag = "estimated_model_assumption"

    # --- PART 1: Correct GST Handling ---
    if not gst_registered:
        eff_gst_rate = _ZERO
    elif gst_rate_pct is not None:
        eff_gst_rate = _validate_pct(_d(gst_rate_pct, "gst_rate_pct"), "gst_rate_pct")
    else:
        eff_gst_rate = cat["gst_rate_pct"]

    if eff_gst_rate == _ZERO:
        net_price = _money(raw_price)
        output_gst_unit = _ZERO
        customer_price = _money(raw_price)
    elif price_includes_gst:
        divisor = _ONE + (eff_gst_rate / _HUNDRED)
        net_price = _money(raw_price / divisor)
        output_gst_unit = _money(raw_price - net_price)
        customer_price = _money(raw_price)
    else:
        net_price = _money(raw_price)
        output_gst_unit = _money(net_price * eff_gst_rate / _HUNDRED)
        customer_price = _money(net_price + output_gst_unit)

    # --- PART 2: COGS & Variable Costs ---
    if cogs_per_unit_inr is not None:
        cogs = _money(_validate_non_negative(_d(cogs_per_unit_inr, "cogs_per_unit_inr"), "cogs_per_unit_inr"))
        cogs_tag = "user_provided_input"
    else:
        eff_cogs_pct = _validate_pct(_d(cogs_pct, "cogs_pct"), "cogs_pct") if cogs_pct is not None else cat["cogs_pct"]
        cogs = _money(net_price * eff_cogs_pct / _HUNDRED)
        cogs_tag = "estimated_model_assumption"

    packaging = _money(_validate_non_negative(_d(packaging_per_unit_inr, "packaging_per_unit_inr"), "packaging_per_unit_inr")) if packaging_per_unit_inr is not None else cat["packaging_inr"]
    shipping = _money(_validate_non_negative(_d(shipping_per_unit_inr, "shipping_per_unit_inr"), "shipping_per_unit_inr")) if shipping_per_unit_inr is not None else _money(cat["shipping_inr"] * plat["shipping_multiplier"])
    fulfilment = _money(_validate_non_negative(_d(fulfilment_fee_per_unit_inr, "fulfilment_fee_per_unit_inr"), "fulfilment_fee_per_unit_inr")) if fulfilment_fee_per_unit_inr is not None else cat["fulfilment_inr"]
    other_var = _money(_validate_non_negative(_d(other_variable_cost_per_unit_inr, "other_variable_cost_per_unit_inr"), "other_variable_cost_per_unit_inr")) if other_variable_cost_per_unit_inr is not None else _ZERO

    eff_plat_fee_pct = _validate_pct(_d(platform_fee_pct, "platform_fee_pct"), "platform_fee_pct") if platform_fee_pct is not None else plat["platform_fee_pct"]
    eff_plat_fee_fixed = _money(_validate_non_negative(_d(platform_fee_fixed_inr, "platform_fee_fixed_inr"), "platform_fee_fixed_inr")) if platform_fee_fixed_inr is not None else plat["platform_fee_fixed_inr"]
    eff_fee_base = platform_fee_base if platform_fee_base in {"net_selling_price", "customer_price"} else plat["platform_fee_base"]
    if platform_fee_base is not None and platform_fee_base not in {"net_selling_price", "customer_price"}:
        raise ValueError("platform_fee_base must be 'net_selling_price' or 'customer_price'.")
    eff_incl_gw = platform_fee_includes_gateway if platform_fee_includes_gateway is not None else plat["platform_fee_includes_gateway"]
    eff_gw_pct = _validate_pct(_d(payment_gateway_fee_pct, "payment_gateway_fee_pct"), "payment_gateway_fee_pct") if payment_gateway_fee_pct is not None else plat["payment_gateway_fee_pct"]
    eff_gw_fixed = _money(_validate_non_negative(_d(payment_gateway_fee_fixed_inr, "payment_gateway_fee_fixed_inr"), "payment_gateway_fee_fixed_inr")) if payment_gateway_fee_fixed_inr is not None else _ZERO

    eff_return_rate = _validate_pct(_d(return_rate_pct, "return_rate_pct"), "return_rate_pct") if return_rate_pct is not None else cat["return_rate_pct"]
    eff_return_cost = _money(_validate_non_negative(_d(return_handling_cost_inr, "return_handling_cost_inr"), "return_handling_cost_inr")) if return_handling_cost_inr is not None else cat["return_handling_cost_inr"]
    exp_return_override = _money(_validate_non_negative(_d(expected_return_cost_per_unit_inr, "expected_return_cost_per_unit_inr"), "expected_return_cost_per_unit_inr")) if expected_return_cost_per_unit_inr is not None else None

    # --- PART 3: CAC & Repeat Treatment ---
    eff_new_pct = _validate_pct(_d(estimated_new_customer_pct, "estimated_new_customer_pct"), "estimated_new_customer_pct") if estimated_new_customer_pct is not None else cat["new_customer_pct"]
    eff_cac = _money(_validate_non_negative(_d(estimated_cac_inr, "estimated_cac_inr"), "estimated_cac_inr")) if estimated_cac_inr is not None else cat["default_cac_inr"]
    eff_repeat_acq = _money(_validate_non_negative(_d(repeat_order_acquisition_cost_inr, "repeat_order_acquisition_cost_inr"), "repeat_order_acquisition_cost_inr")) if repeat_order_acquisition_cost_inr is not None else cat["repeat_acq_cost_inr"]

    unit = _compute_unit_block(
        net_price=net_price,
        customer_price=customer_price,
        output_gst=output_gst_unit,
        gst_rate=eff_gst_rate,
        cogs=cogs,
        packaging=packaging,
        shipping=shipping,
        platform_fee_pct=eff_plat_fee_pct,
        platform_fee_fixed=eff_plat_fee_fixed,
        platform_fee_base=eff_fee_base,
        platform_fee_includes_gateway=eff_incl_gw,
        payment_gateway_fee_pct=eff_gw_pct,
        payment_gateway_fee_fixed=eff_gw_fixed,
        fulfilment_fee=fulfilment,
        return_rate_pct=eff_return_rate,
        return_handling_cost=eff_return_cost,
        expected_return_cost_override=exp_return_override,
        other_var_cost=other_var,
        new_customer_pct=eff_new_pct,
        new_customer_cac=eff_cac,
        repeat_acq_cost=eff_repeat_acq,
    )

    # --- PART 4: Startup Investment Classification ---
    allocation = _allocate_startup_budget(
        budget=budget,
        preset_split=cat["startup_split"],
        custom_allocation=custom_startup_allocation,
        capex_breakdown=capex_breakdown,
    )
    alloc_dec = allocation.pop("_dec")
    marketing_pool = alloc_dec["marketing_pool"]
    if allocated_marketing_budget_override_inr is not None:
        marketing_pool = _money(_validate_non_negative(_d(allocated_marketing_budget_override_inr, "allocated_marketing_budget_override_inr"), "allocated_marketing_budget_override_inr"))
        allocation["allocated_marketing_budget_inr"] = _f(marketing_pool)

    # --- PART 7: Operating Expense Breakdown ---
    opex_keys = ["salaries_inr", "rent_inr", "software_subscriptions_inr", "utilities_inr", "professional_fees_inr", "other_recurring_expenses_inr"]
    if operating_expenses_breakdown is not None:
        opex_dec = {k: _money(_validate_non_negative(_d(operating_expenses_breakdown.get(k, 0.0), k), k)) for k in opex_keys}
        fixed_monthly = _money(sum(opex_dec.values(), _ZERO))
        opex_tag = "user_provided_input"
    elif monthly_fixed_cost_inr is not None:
        fixed_monthly = _money(_validate_non_negative(_d(monthly_fixed_cost_inr, "monthly_fixed_cost_inr"), "monthly_fixed_cost_inr"))
        opex_dec = {k: _ZERO for k in opex_keys}
        opex_dec["other_recurring_expenses_inr"] = fixed_monthly
        opex_tag = "user_provided_input"
    else:
        opex_dec = dict(plat["fixed_breakdown"])
        fixed_monthly = _money(sum(opex_dec.values(), _ZERO))
        opex_tag = "estimated_model_assumption"

    # Orders & Growth validation
    if initial_monthly_orders is not None:
        if int(initial_monthly_orders) < 0:
            raise ValueError("'initial_monthly_orders' cannot be negative.")
        init_orders = int(initial_monthly_orders)
    else:
        init_orders = int(cat["initial_monthly_orders"])

    eff_growth_pct = _d(monthly_growth_rate_pct, "monthly_growth_rate_pct") if monthly_growth_rate_pct is not None else cat["monthly_growth_rate_pct"]
    if eff_growth_pct < Decimal("-100") or eff_growth_pct > Decimal("500"):
        raise ValueError(f"'monthly_growth_rate_pct' must be between -100% and 500% (got {eff_growth_pct}%).")

    ad_override = _money(_validate_non_negative(_d(monthly_ad_spend_inr, "monthly_ad_spend_inr"), "monthly_ad_spend_inr")) if monthly_ad_spend_inr is not None else None

    # --- PART 5: Corrected Break-Even ---
    be_units_ex_cac = _break_even_units(fixed_monthly, unit["contrib_ex_cac"])
    be_units_incl_acq = _break_even_units(fixed_monthly, unit["contrib_after_acq"])
    be_rev_ex_gst = _money(net_price * be_units_incl_acq) if be_units_incl_acq is not None else None
    be_collections_incl_gst = _money(customer_price * be_units_incl_acq) if be_units_incl_acq is not None else None

    init_launch_exp = alloc_dec["initial_launch_expenditure"]
    init_recovery_units = int(math.ceil(init_launch_exp / unit["contrib_after_acq"])) if unit["contrib_after_acq"] > _ZERO else None
    unit_econ_negative = unit["contrib_after_acq"] <= _ZERO

    # Zero-revenue runway (explicit None check for ad_override!)
    planned_monthly_ad = ad_override if ad_override is not None else _money(marketing_pool / Decimal("12"))
    monthly_burn_zero_rev = _money(fixed_monthly + planned_monthly_ad)
    runway_zero_rev = _f((budget - init_launch_exp) / monthly_burn_zero_rev, Decimal("0.1")) if monthly_burn_zero_rev > _ZERO else None

    # --- PART 8: GST ITC Parameters ---
    eff_input_gst_rate = _validate_pct(_d(input_gst_rate_pct, "input_gst_rate_pct"), "input_gst_rate_pct") if input_gst_rate_pct is not None else cat["input_gst_rate_pct"]
    if not gst_registered or not input_tax_credit_eligible:
        eff_itc_pct = _ZERO
    elif input_tax_credit_eligible_pct is not None:
        eff_itc_pct = _validate_pct(_d(input_tax_credit_eligible_pct, "input_tax_credit_eligible_pct"), "input_tax_credit_eligible_pct")
    else:
        eff_itc_pct = _HUNDRED

    # --- PART 9: Working Capital (Month-1 Run-Rate Estimate) ---
    eff_inv_days = int(inventory_days) if inventory_days is not None else int(cat["inventory_days"])
    eff_rec_days = int(receivable_days) if receivable_days is not None else int(cat["receivable_days"])
    eff_pay_days = int(payable_days) if payable_days is not None else int(cat["payable_days"])
    if min(eff_inv_days, eff_rec_days, eff_pay_days) < 0:
        raise ValueError("Working capital days (inventory/receivable/payable) cannot be negative.")

    run_rate_cogs = _money(cogs * init_orders)
    run_rate_billed = _money(customer_price * init_orders)
    inv_value = _money((run_rate_cogs / Decimal("30")) * eff_inv_days)
    ar_value = _money((run_rate_billed / Decimal("30")) * eff_rec_days)
    ap_value = _money((run_rate_cogs / Decimal("30")) * eff_pay_days)
    nwc = _money(inv_value + ar_value - ap_value)
    ccc_days = eff_inv_days + eff_rec_days - eff_pay_days

    # --- PART 10: Cashflow Parameters ---
    eff_col_delay = _validate_non_negative(_d(customer_payment_collection_delay_days, "customer_payment_collection_delay_days"), "customer_payment_collection_delay_days") if customer_payment_collection_delay_days is not None else Decimal(str(eff_rec_days))
    eff_sup_delay = _validate_non_negative(_d(supplier_payment_delay_days, "supplier_payment_delay_days"), "supplier_payment_delay_days") if supplier_payment_delay_days is not None else Decimal(str(eff_pay_days))
    inv_pay_override = _money(_validate_non_negative(_d(monthly_inventory_purchase_payments_inr, "monthly_inventory_purchase_payments_inr"), "monthly_inventory_purchase_payments_inr")) if monthly_inventory_purchase_payments_inr is not None else None
    capex_pay = _money(_validate_non_negative(_d(monthly_capex_payments_inr, "monthly_capex_payments_inr"), "monthly_capex_payments_inr"))
    loan_pay = _money(_validate_non_negative(_d(monthly_loan_repayments_inr, "monthly_loan_repayments_inr"), "monthly_loan_repayments_inr"))
    tax_pay_override = _money(_validate_non_negative(_d(monthly_tax_payments_inr, "monthly_tax_payments_inr"), "monthly_tax_payments_inr")) if monthly_tax_payments_inr is not None else None
    other_cash_out = _money(_validate_non_negative(_d(monthly_other_cash_outflows_inr, "monthly_other_cash_outflows_inr"), "monthly_other_cash_outflows_inr"))
    eff_refunds_pct = _validate_pct(_d(refunds_pct, "refunds_pct"), "refunds_pct") if refunds_pct is not None else eff_return_rate

    # --- PART 12: Scenarios ---
    scenario_mult_map = {}
    for sname, defaults in _DEFAULT_SCENARIO_MULTIPLIERS.items():
        if custom_scenario_multipliers and sname in custom_scenario_multipliers:
            cm = custom_scenario_multipliers[sname]
            scenario_mult_map[sname] = {
                k: _validate_non_negative(_d(cm.get(k, float(v)), f"{sname}.{k}"), f"{sname}.{k}")
                for k, v in defaults.items()
            }
        else:
            scenario_mult_map[sname] = defaults

    scenarios = {
        sname: _project_12_months_scenario(
            budget=budget,
            initial_launch_exp=init_launch_exp,
            marketing_pool=marketing_pool,
            unit=unit,
            fixed_monthly=fixed_monthly,
            base_orders=init_orders,
            growth_rate_pct=eff_growth_pct,
            monthly_ad_budget_override=ad_override,
            gst_registered=gst_registered,
            input_gst_rate_pct=eff_input_gst_rate,
            itc_eligible_pct=eff_itc_pct,
            collection_delay_days=eff_col_delay,
            supplier_delay_days=eff_sup_delay,
            monthly_inventory_purchase_payments=inv_pay_override,
            monthly_capex_payments=capex_pay,
            monthly_loan_repayments=loan_pay,
            monthly_tax_payments=tax_pay_override,
            monthly_other_cash_outflows=other_cash_out,
            refunds_pct=eff_refunds_pct,
            scenario_mults=mults,
        )
        for sname, mults in scenario_mult_map.items()
    }

    # --- PART 11: Customer & Business Metrics ---
    base_m1 = scenarios["base"]["months"][0]
    total_orders_m1 = base_m1["units_sold"]
    aov_ex_gst = _money(Decimal(str(base_m1["revenue_ex_gst_inr"])) / total_orders_m1) if total_orders_m1 > 0 else net_price
    eff_freq_yr = _validate_non_negative(_d(purchase_frequency_per_year, "purchase_frequency_per_year"), "purchase_frequency_per_year") if purchase_frequency_per_year is not None else cat["purchase_frequency_per_year"]
    eff_lifespan_yr = _validate_non_negative(_d(average_customer_lifespan_years, "average_customer_lifespan_years"), "average_customer_lifespan_years") if average_customer_lifespan_years is not None else cat["avg_lifespan_years"]

    ltv = _money(aov_ex_gst * eff_freq_yr * eff_lifespan_yr * (unit["contrib_margin_pct"] / _HUNDRED))
    ltv_cac = _f(ltv / eff_cac, Decimal("0.01")) if eff_cac > _ZERO else None

    if retained_customers is not None and eligible_previous_customers is not None:
        ret_c = _validate_non_negative(_d(retained_customers, "retained_customers"), "retained_customers")
        elig_c = _validate_non_negative(_d(eligible_previous_customers, "eligible_previous_customers"), "eligible_previous_customers")
        retention_rate = _f((ret_c / elig_c) * _HUNDRED, Decimal("0.1")) if elig_c > _ZERO else None
        retention_tag = "user_provided_input"
    else:
        retention_rate = _f((_ONE - (eff_new_pct / _HUNDRED)) * _HUNDRED, Decimal("0.1"))
        retention_tag = "estimated_model_assumption"

    # --- Warnings ---
    warnings: list[str] = []
    if unit["contrib_ex_cac"] <= _ZERO:
        warnings.append(
            f"Negative contribution before acquisition: net selling price (₹{net_price:,.2f} ex-GST) does not cover variable cost (₹{unit['variable_cost']:,.2f})."
        )
    elif unit_econ_negative:
        warnings.append(
            f"Negative contribution after acquisition (₹{unit['contrib_after_acq']:,.2f}/order): net selling price (₹{net_price:,.2f}) minus variable cost (₹{unit['variable_cost']:,.2f}) and blended CAC (₹{unit['expected_cac_per_order']:,.2f}) is <= 0."
        )
    if scenarios["base"]["marketing_exhausted_month"] is not None:
        warnings.append(
            f"Marketing budget exhausted in Month {scenarios['base']['marketing_exhausted_month']} (Base scenario). Subsequent ad spend capped at ₹0."
        )
    if fixed_monthly > budget * Decimal("0.45"):
        warnings.append(
            f"High fixed monthly operating cost (₹{fixed_monthly:,.0f}/mo) exceeds 45% of startup budget (₹{budget:,.0f})."
        )
    if budget < Decimal("50000"):
        warnings.append("Tight launch budget (< ₹50,000): prioritize lean organic channels and small-batch inventory.")
    if gst_registered and cat_key == "food":
        warnings.append("Food/restaurant GST rules (e.g., 5% scheme) often restrict Input Tax Credit — verify ITC eligibility with a CA.")

    # --- Build Final Schema (Part 14 + backward-friendly structure) ---
    result: dict[str, Any] = {
        # Top-level illustrative corrected fields (Part 14)
        "customer_price_inr": _f(customer_price),
        "net_selling_price_inr": _f(net_price),
        "output_gst_per_unit_inr": _f(output_gst_unit),
        "cogs_per_unit_inr": _f(cogs),
        "variable_cost_per_unit_inr": _f(unit["variable_cost"]),
        "gross_profit_per_unit_inr": _f(unit["gross_profit"]),
        "gross_margin_pct": _f(unit["gross_margin_pct"], Decimal("0.1")),
        "contribution_ex_cac_inr": _f(unit["contrib_ex_cac"]),
        "expected_cac_per_order_inr": _f(unit["expected_cac_per_order"]),
        "contribution_after_acquisition_inr": _f(unit["contrib_after_acq"]),
        "break_even_units_ex_cac": be_units_ex_cac,
        "break_even_units_incl_acquisition": be_units_incl_acq,
        "break_even_revenue_ex_gst_inr": _f(be_rev_ex_gst),
        "initial_launch_expenditure_inr": allocation["initial_launch_expenditure_inr"],
        "actual_capex_inr": allocation["actual_capex_inr"],
        "monthly_operating_profit_inr": base_m1["operating_profit_inr"],
        "net_gst_payable_inr": base_m1["net_gst_payable_inr"],
        "working_capital_requirement_inr": _f(nwc),
        "cash_balance_inr": base_m1["closing_cash_inr"],
        "ltv_inr": _f(ltv),
        "ltv_cac_ratio": ltv_cac,

        # Structured Detailed Blocks
        "inputs_resolved": {
            "category_preset": cat["label"],
            "category_key": cat_key,
            "business_archetype": cat.get("archetype", cat_key),
            "unit_label": cat.get("unit_label", "orders"),
            "platform_preset": plat["label"],
            "platform_key": plat_key,
            "budget_inr": _f(budget),
            "price_source_tag": price_tag,
            "cogs_source_tag": cogs_tag,
            "opex_source_tag": opex_tag,
            "gst_registered": gst_registered,
            "price_includes_gst": price_includes_gst,
            "gst_rate_pct": _f(eff_gst_rate, Decimal("0.1")),
            "platform_fee_base": eff_fee_base,
            "platform_fee_includes_gateway": eff_incl_gw,
            "initial_monthly_orders": init_orders,
            "monthly_growth_rate_pct": _f(eff_growth_pct, Decimal("0.1")),
            "compliance_note": cat["compliance_note"],
        },
        "startup_allocation": allocation,
        "unit_economics": {
            "customer_price_inr": _f(customer_price),
            "net_selling_price_inr": _f(net_price),
            "gst_rate_pct": _f(eff_gst_rate, Decimal("0.1")),
            "output_gst_per_unit_inr": _f(output_gst_unit),
            "cogs_per_unit_inr": _f(cogs),
            "packaging_per_unit_inr": _f(packaging),
            "shipping_per_unit_inr": _f(shipping),
            "platform_fee_pct": _f(eff_plat_fee_pct, Decimal("0.01")),
            "platform_fee_fixed_inr": _f(eff_plat_fee_fixed),
            "platform_fee_per_unit_inr": _f(unit["platform_fee"]),
            "payment_gateway_fee_per_unit_inr": _f(unit["gateway_fee"]),
            "fulfilment_fee_per_unit_inr": _f(fulfilment),
            "expected_return_cost_per_unit_inr": _f(unit["expected_return_cost"]),
            "other_variable_cost_per_unit_inr": _f(other_var),
            "variable_cost_per_unit_inr": _f(unit["variable_cost"]),
            "gross_profit_per_unit_inr": _f(unit["gross_profit"]),
            "gross_margin_pct": _f(unit["gross_margin_pct"], Decimal("0.1")),
            "contribution_ex_cac_inr": _f(unit["contrib_ex_cac"]),
            "contribution_margin_pct": _f(unit["contrib_margin_pct"], Decimal("0.1")),
            "estimated_new_customer_pct": _f(unit["new_customer_pct"], Decimal("0.1")),
            "repeat_customer_pct": _f(unit["repeat_customer_pct"], Decimal("0.1")),
            "new_customer_cac_inr": _f(eff_cac),
            "repeat_order_acquisition_cost_inr": _f(eff_repeat_acq),
            "expected_cac_per_order_inr": _f(unit["expected_cac_per_order"]),
            "contribution_after_acquisition_inr": _f(unit["contrib_after_acq"]),
            "contribution_after_acquisition_margin_pct": _f(unit["contrib_after_acq_margin_pct"], Decimal("0.1")),
            "contribution_label": "Estimated Contribution After Acquisition (not net profit)",
            "unit_economics_negative": unit_econ_negative,
        },
        "operating_expenses": {
            "label": "Estimated Operating Expenses (Pre-interest, Pre-tax, Pre-depreciation)",
            "monthly_fixed_cost_inr": _f(fixed_monthly),
            "breakdown": {k: _f(v) for k, v in opex_dec.items()},
            "data_tag": opex_tag,
        },
        "gst_tracking": {
            "gst_registered": gst_registered,
            "output_gst_per_unit_inr": _f(output_gst_unit),
            "input_gst_rate_pct": _f(eff_input_gst_rate, Decimal("0.1")),
            "input_tax_credit_eligible_pct": _f(eff_itc_pct, Decimal("0.1")),
            "month1_output_gst_inr": base_m1["output_gst_inr"],
            "month1_eligible_input_gst_inr": base_m1["eligible_input_gst_inr"],
            "month1_net_gst_payable_inr": base_m1["net_gst_payable_inr"],
            "month1_excess_itc_inr": base_m1["excess_input_tax_credit_inr"],
            "year1_net_gst_payable_inr": scenarios["base"]["year1_net_gst_payable_inr"],
            "disclosure": "Estimated only. Actual ITC eligibility depends on GST registration, tax invoices, HSN rules, and business usage. Verify with a CA.",
            "data_tag": "requires_professional_verification",
        },
        "working_capital": {
            "inventory_days": eff_inv_days,
            "receivable_days": eff_rec_days,
            "payable_days": eff_pay_days,
            "cash_conversion_cycle_days": ccc_days,
            "inventory_value_inr": _f(inv_value),
            "accounts_receivable_inr": _f(ar_value),
            "accounts_payable_inr": _f(ap_value),
            "net_working_capital_inr": _f(nwc),
            "data_tag": "estimated_model_assumption",
        },
        "break_even": {
            "monthly_fixed_cost_inr": _f(fixed_monthly),
            "break_even_units_ex_cac": be_units_ex_cac,
            "break_even_units_incl_acquisition": be_units_incl_acq,
            "break_even_revenue_ex_gst_inr": _f(be_rev_ex_gst),
            "break_even_customer_collections_incl_gst_inr": _f(be_collections_incl_gst),
            "initial_launch_expenditure_inr": allocation["initial_launch_expenditure_inr"],
            "initial_investment_recovery_units": init_recovery_units,
            "base_first_profitable_month": scenarios["base"]["first_profitable_month"],
            "base_cumulative_operating_break_even_month": scenarios["base"]["cumulative_operating_break_even_month"],
            "base_cash_investment_payback_month": scenarios["base"]["cash_investment_payback_month"],
            "runway_months_zero_revenue": runway_zero_rev,
        },
        "customer_metrics": {
            "aov_ex_gst_inr": _f(aov_ex_gst),
            "purchase_frequency_per_year": _f(eff_freq_yr, Decimal("0.1")),
            "average_customer_lifespan_years": _f(eff_lifespan_yr, Decimal("0.1")),
            "ltv_inr": _f(ltv),
            "ltv_label": "Simplified contribution-based LTV estimate (ex-GST AOV × freq × lifespan × contribution margin)",
            "ltv_cac_ratio": ltv_cac,
            "return_rate_pct": _f(eff_return_rate, Decimal("0.1")),
            "retention_rate_pct": retention_rate,
            "retention_data_tag": retention_tag,
        },
        "scenarios": scenarios,
        "warnings": warnings,
        "data_transparency": {
            "math_engine": "100% deterministic Python with Decimal precision (src/finance.py)",
            "operating_profit_label": "Estimated Operating Profit (Pre-interest, Pre-tax and Pre-depreciation)",
            "price_tag": price_tag,
            "cogs_tag": cogs_tag,
            "opex_tag": opex_tag,
            "presets_disclaimer": "Category and platform presets are estimated model assumptions, NOT verified industry benchmarks.",
            "accounting_disclaimer": "Simplified startup estimation engine — NOT statutory accounting, GST return, or income tax compliance.",
            "simplified_estimates": [
                "Income tax is excluded (depends on entity structure, deductions & tax regime).",
                "GST ITC uses a flat percentage estimate on variable costs + ad spend.",
                "Cashflow uses continuous 30-day lag approximation for collection & supplier delays.",
                "LTV is a simplified contribution-based estimate (no cohort churn decay curve).",
                "Depreciation & interest expense are excluded from operating profit.",
            ],
        },
    }

    sanitized = _sanitize_json(result)
    # Fail loudly if non-standard JSON tokens (NaN/Infinity) ever leak
    json.dumps(sanitized, allow_nan=False)
    return sanitized


if __name__ == "__main__":
    print("=== SANITY 1: Skincare D2C (₹2,00,000 | GST-incl ₹1,150 | 18% GST) ===")
    s1 = simulate_financials(category="Skincare", platform="Instagram", budget_inr=200000, benchmark_price_inr=1150.0)
    print(f"Customer price: ₹{s1['customer_price_inr']} | Net (ex-GST): ₹{s1['net_selling_price_inr']} | Output GST: ₹{s1['output_gst_per_unit_inr']}")
    print(f"COGS: ₹{s1['cogs_per_unit_inr']} | Var Cost: ₹{s1['variable_cost_per_unit_inr']} | Gross Margin: {s1['gross_margin_pct']}%")
    print(f"Contrib ex-CAC: ₹{s1['contribution_ex_cac_inr']} | Blended CAC: ₹{s1['expected_cac_per_order_inr']} | After Acq: ₹{s1['contribution_after_acquisition_inr']}")
    print(f"Init Launch Exp: ₹{s1['initial_launch_expenditure_inr']} | Actual CapEx: ₹{s1['actual_capex_inr']} | Budget Check: ₹{s1['startup_allocation']['sum_check_inr']}")
    print(f"BE Units (incl acq): {s1['break_even_units_incl_acquisition']} | BE Rev ex-GST: ₹{s1['break_even_revenue_ex_gst_inr']} | Payback (Cash): M{s1['break_even']['base_cash_investment_payback_month']}")
    print(f"Base Y1 Rev ex-GST: ₹{s1['scenarios']['base']['year1_revenue_ex_gst_inr']} | Op Profit: ₹{s1['scenarios']['base']['year1_operating_profit_inr']} | End Cash: ₹{s1['scenarios']['base']['ending_cash_inr']}")
    print(f"LTV: ₹{s1['ltv_inr']} | LTV:CAC: {s1['ltv_cac_ratio']} | NWC: ₹{s1['working_capital_requirement_inr']}")

    print("\n=== SANITY 2: Cloud Kitchen (₹3,00,000 | Zomato/Swiggy | 5% GST) ===")
    s2 = simulate_financials(category="Cloud Kitchen", platform="Zomato/Swiggy", budget_inr=300000)
    print(f"Customer: ₹{s2['customer_price_inr']} | Net: ₹{s2['net_selling_price_inr']} | Var Cost: ₹{s2['variable_cost_per_unit_inr']} | After Acq: ₹{s2['contribution_after_acquisition_inr']}")
    print(f"BE Units: {s2['break_even_units_incl_acquisition']} | Y1 Rev ex-GST: ₹{s2['scenarios']['base']['year1_revenue_ex_gst_inr']} | Warnings: {s2['warnings']}")

    print("\n=== SANITY 3: Negative-Margin Stress Test (₹299 incl GST, ₹120 COGS, ₹220 CAC) ===")
    s3 = simulate_financials(category="Skincare", platform="Marketplace", budget_inr=150000, selling_price_inr=299.0, cogs_per_unit_inr=120.0, estimated_cac_inr=220.0)
    print(f"Negative flag: {s3['unit_economics']['unit_economics_negative']} | After Acq: ₹{s3['contribution_after_acquisition_inr']} | BE Units: {s3['break_even_units_incl_acquisition']}")
    print(f"Warnings: {s3['warnings']}")
