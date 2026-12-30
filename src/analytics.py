"""Stage 3a: Deterministic Market Analytics Engine for BizPilot AI.

Computes exact, reproducible Pandas statistics from data/processed/ CSVs.
Never estimates or hallucinates missing coverage — unrelated categories or
out-of-scope cities return explicit coverage flags and warnings.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np
import pandas as pd

from src.config import PROCESSED_DATA_DIR


# Mapping user category/idea text to Delhi NIC sector_group values & keywords
_SECTOR_RULES: list[tuple[list[str], str, list[str]]] = [
    (
        ["skincare", "skin care", "cosmetic", "beauty", "makeup", "haircare", "hair care", "grooming", "personal care", "perfume", "soap", "salon", "spa"],
        "Beauty & Personal Care",
        ["cosmetic", "beauty", "hair", "toilet", "perfume", "soap", "salon", "spa", "skin"],
    ),
    (
        ["fashion", "clothing", "apparel", "garment", "streetwear", "ethnic", "boutique", "footwear", "shoes", "textile", "hosiery"],
        "Apparel & Textiles",
        ["garment", "clothing", "apparel", "textile", "hosiery", "footwear", "leather", "fabric"],
    ),
    (
        ["food", "cloud kitchen", "kitchen", "restaurant", "cafe", "bakery", "tiffin", "catering", "beverage", "snack", "sweet", "hotel"],
        "Food & Hospitality",
        ["food", "restaurant", "hotel", "bakery", "catering", "beverage", "sweet", "cafe", "meal"],
    ),
    (
        ["saas", "software", "app", "ai ", "tech", "it ", "digital", "agency", "marketing", "web", "ecommerce platform"],
        "IT & Digital Services",
        ["software", "computer", "data processing", "advertising", "marketing", "web", "it "],
    ),
    (
        ["jewellery", "jewelry", "accessories", "watch", "bag"],
        "Jewellery & Accessories",
        ["jewellery", "jewelry", "ornament", "precious"],
    ),
    (
        ["auto", "tyre", "car", "bike", "ev ", "motor"],
        "Automotive & Parts",
        ["motor vehicle", "auto", "tyre"],
    ),
    (
        ["logistics", "courier", "travel", "delivery", "transport"],
        "Logistics & Travel",
        ["travel", "transport", "courier", "logistic"],
    ),
    (
        ["education", "edtech", "tutor", "coaching", "health", "clinic", "fitness", "wellness", "yoga"],
        "Education & Health",
        ["education", "health", "clinic", "hospital", "social work", "tutor"],
    ),
]

# Mapping user category/idea text to cosmetics_clean.csv category values
_COSMETIC_CAT_MAP: dict[str, list[str]] = {
    "skincare": ["skincare"],
    "skin care": ["skincare"],
    "serum": ["skincare"],
    "moisturizer": ["skincare"],
    "sunscreen": ["skincare"],
    "cleanser": ["skincare"],
    "beauty": ["skincare", "face", "lips", "eyes", "body", "hair"],
    "cosmetic": ["skincare", "face", "lips", "eyes", "body", "hair"],
    "makeup": ["face", "lips", "eyes"],
    "lips": ["lips"],
    "lipstick": ["lips"],
    "eyes": ["eyes"],
    "face": ["face"],
    "foundation": ["face"],
    "body": ["body"],
    "soap": ["body"],
    "hair": ["hair"],
    "haircare": ["hair"],
    "hair care": ["hair"],
    "shampoo": ["hair"],
}

_KNOWN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Delhi", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
    "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
    "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
    "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh",
    "Uttarakhand", "West Bengal", "Chandigarh", "Puducherry", "Jammu & Kashmir",
]

_CITY_TO_STATE = {
    "delhi": "Delhi", "new delhi": "Delhi", "ncr": "Delhi",
    "mumbai": "Maharashtra", "pune": "Maharashtra", "nagpur": "Maharashtra",
    "bengaluru": "Karnataka", "bangalore": "Karnataka", "mysuru": "Karnataka",
    "hyderabad": "Telangana",
    "chennai": "Tamil Nadu", "coimbatore": "Tamil Nadu",
    "kolkata": "West Bengal",
    "ahmedabad": "Gujarat", "surat": "Gujarat", "vadodara": "Gujarat",
    "jaipur": "Rajasthan", "udaipur": "Rajasthan",
    "lucknow": "Uttar Pradesh", "noida": "Uttar Pradesh", "kanpur": "Uttar Pradesh",
    "gurugram": "Haryana", "gurgaon": "Haryana", "faridabad": "Haryana",
    "kochi": "Kerala", "thiruvananthapuram": "Kerala",
    "chandigarh": "Chandigarh", "indore": "Madhya Pradesh", "bhopal": "Madhya Pradesh",
    "patna": "Bihar", "guwahati": "Assam", "bhubaneswar": "Odisha",
}


def _safe_float(val: Any, decimals: int = 2) -> float | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    try:
        v = float(val)
        return None if (np.isnan(v) or np.isinf(v)) else round(v, decimals)
    except (TypeError, ValueError):
        return None


def _resolve_state(location: str) -> str:
    loc = (location or "").strip().lower()
    for city, state in _CITY_TO_STATE.items():
        if city in loc:
            return state
    for state in _KNOWN_STATES:
        if state.lower() in loc:
            return state
    return "India"


def _normalize_gender(gender: str) -> str | None:
    g = (gender or "").strip().lower()
    if any(w in g for w in ["female", "woman", "women", "girl"]):
        return "Female"
    if any(w in g for w in ["male", "man", "men", "boy"]):
        return "Male"
    return None


def _normalize_age_group(age_group: str) -> str | None:
    a = (age_group or "").strip().replace("–", "-").replace(" ", "")
    valid = ["18-25", "26-35", "36-45", "46-55", "56+"]
    for v in valid:
        if v in a:
            return v
    return None


@lru_cache(maxsize=1)
def _load_data() -> dict[str, pd.DataFrame]:
    """Load only needed columns from cleaned CSV datasets to keep RAM low."""
    return {
        "delhi": pd.read_csv(
            PROCESSED_DATA_DIR / "delhi_enterprises_clean.csv",
            usecols=["pincode", "reg_year", "nic_code", "activity_description", "sector_group"],
            dtype={"pincode": str, "nic_code": str},
            low_memory=False,
        ),
        "cosmetics": pd.read_csv(
            PROCESSED_DATA_DIR / "cosmetics_clean.csv",
            usecols=[
                "product_name", "brand", "website", "country", "category",
                "subcategory", "price_inr", "price_tier", "rating", "review_count", "form",
            ],
            low_memory=False,
        ),
        "customers": pd.read_csv(PROCESSED_DATA_DIR / "customer_behavior_clean.csv", low_memory=False),
        "macro": pd.read_csv(PROCESSED_DATA_DIR / "macro_asi_clean.csv", low_memory=False),
        "trends": pd.read_csv(PROCESSED_DATA_DIR / "fashion_trends_clean.csv", low_memory=False),
    }


def analyze_delhi_market(category: str, location: str = "Delhi", idea: str = "") -> dict[str, Any]:
    """Analyze Central Delhi business density, growth trend, and pincode hotspots."""
    df = _load_data()["delhi"]
    combined_text = f"{category} {idea}".lower()
    is_delhi = any(k in (location or "").lower() for k in ["delhi", "ncr", "new delhi"])

    matched_sector = None
    matched_keywords: list[str] = []
    for triggers, sector_label, kws in _SECTOR_RULES:
        if any(t in combined_text for t in triggers):
            matched_sector = sector_label
            matched_keywords = kws
            break

    if matched_sector:
        sector_mask = df["sector_group"] == matched_sector
        sub = df[sector_mask]
        # Keep keyword subset if sector is broad and keywords exist (word-boundary regex to avoid e.g. 'spa' in 'newspapers')
        if matched_keywords and len(sub) > 0:
            kw_pattern = r"\b(?:" + "|".join(k.strip() for k in matched_keywords) + r")"
            kw_sub = df[df["activity_description"].fillna("").str.lower().str.contains(kw_pattern, regex=True)]
            if len(kw_sub) >= 30:
                sub = kw_sub
    else:
        matched_sector = "All Sectors (Broad Fallback)"
        sub = df

    total_delhi = int(len(df))
    matched_count = int(len(sub))
    share_pct = round((matched_count / total_delhi) * 100.0, 2) if total_delhi else 0.0

    # Yearly registrations (2020-2026)
    yearly = (
        sub.dropna(subset=["reg_year"])
        .groupby("reg_year")
        .size()
        .reset_index(name="registrations")
        .sort_values("reg_year")
    )
    yearly_trend = [
        {"year": int(r["reg_year"]), "registrations": int(r["registrations"])}
        for _, r in yearly.iterrows()
    ]

    # Top 10 high-density pincodes (saturated hubs)
    valid_pin = sub[sub["pincode"] != "UNKNOWN"]
    pin_counts = valid_pin["pincode"].value_counts()
    top_pincodes = [
        {"pincode": str(pin), "count": int(cnt)}
        for pin, cnt in pin_counts.head(10).items()
    ]

    # Lower-density emerging pincodes (at least 3 matching businesses to avoid noise)
    emerging_candidates = pin_counts[pin_counts >= 3].tail(8)
    emerging_pincodes = [
        {"pincode": str(pin), "count": int(cnt)}
        for pin, cnt in emerging_candidates.sort_values(ascending=True).items()
    ]

    # Top 8 NIC activities
    top_activities = [
        {
            "nic_code": str(nic),
            "description": str(desc)[:110],
            "count": int(cnt),
        }
        for (nic, desc), cnt in sub.groupby(["nic_code", "activity_description"]).size().sort_values(ascending=False).head(8).items()
    ]

    # Overall sector breakdown in Central Delhi (for context chart)
    sector_dist = [
        {"sector": str(s), "count": int(c)}
        for s, c in df["sector_group"].value_counts().head(10).items()
    ]

    warnings = ["Dataset covers ONLY Central district in Delhi (not all 11 Delhi districts)."]
    if not is_delhi:
        warnings.append(
            f"Requested location '{location}' is outside Delhi — Central Delhi data is shown ONLY as an urban Indian business-density benchmark, NOT local competitor count for {location}."
        )

    return {
        "matched": matched_sector != "All Sectors (Broad Fallback)",
        "is_exact_location_match": is_delhi,
        "matched_sector": matched_sector,
        "total_delhi_records": total_delhi,
        "matched_businesses": matched_count,
        "share_of_central_delhi_pct": share_pct,
        "unique_pincodes_with_activity": int(valid_pin["pincode"].nunique()),
        "yearly_registrations": yearly_trend,
        "top_pincodes": top_pincodes,
        "emerging_pincodes": emerging_pincodes,
        "top_activities": top_activities,
        "sector_distribution": sector_dist,
        "data_scope": "central_delhi_only",
        "source_file": "delhi_enterprises_clean.csv",
        "warnings": warnings,
    }


def analyze_competitors(category: str, country: str = "India", idea: str = "") -> dict[str, Any]:
    """Analyze verified Indian cosmetics competitors & pricing.

    Honest refusal: returns matched=False for non-cosmetic categories so we
    never pollute e.g. a cloud-kitchen report with lipstick competitors.
    """
    df = _load_data()["cosmetics"]
    combined_text = f"{category} {idea}".lower()

    matched_cats: set[str] = set()
    for keyword, cats in _COSMETIC_CAT_MAP.items():
        if keyword in combined_text:
            matched_cats.update(cats)

    if not matched_cats:
        return {
            "matched": False,
            "country": country,
            "matched_categories": [],
            "reason": (
                f"No direct competitor product dataset matches '{category}'. "
                "The verified competitor catalog currently covers beauty & personal care "
                "(skincare, face, lips, eyes, body, hair) on Amazon, Flipkart, and Sephora."
            ),
            "data_scope": "no_direct_dataset_match",
            "source_file": "cosmetics_clean.csv",
        }

    sub = df[(df["country"] == country) & (df["category"].isin(sorted(matched_cats)))].copy()
    priced = sub.dropna(subset=["price_inr"])

    q = priced["price_inr"].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).to_dict() if len(priced) else {}
    price_summary = {
        "currency": "INR",
        "count_priced": int(len(priced)),
        "min": _safe_float(priced["price_inr"].min()) if len(priced) else None,
        "p10": _safe_float(q.get(0.1)),
        "q25": _safe_float(q.get(0.25)),
        "median": _safe_float(q.get(0.5)),
        "q75": _safe_float(q.get(0.75)),
        "p90": _safe_float(q.get(0.9)),
        "max": _safe_float(priced["price_inr"].max()) if len(priced) else None,
        "mean": _safe_float(priced["price_inr"].mean()) if len(priced) else None,
    }

    price_tiers = [
        {"tier": str(t), "count": int(c)}
        for t, c in sub["price_tier"].value_counts().items()
        if t in {"Budget", "Mid", "Premium", "Luxury"}
    ]

    platforms = [
        {"website": str(w), "count": int(c), "median_price_inr": _safe_float(sub.loc[sub["website"] == w, "price_inr"].median())}
        for w, c in sub["website"].value_counts().items()
    ]

    subcategories = [
        {"subcategory": str(sc), "count": int(c), "median_price_inr": _safe_float(sub.loc[sub["subcategory"] == sc, "price_inr"].median())}
        for sc, c in sub["subcategory"].value_counts().head(10).items()
    ]

    brand_stats = (
        sub[sub["brand"] != "Unknown"]
        .groupby("brand")
        .agg(
            product_count=("product_name", "count"),
            median_price_inr=("price_inr", "median"),
            avg_rating=("rating", "mean"),
            total_reviews=("review_count", "sum"),
        )
        .reset_index()
        .sort_values(["product_count", "total_reviews"], ascending=[False, False])
        .head(12)
    )
    top_brands = [
        {
            "brand": str(r["brand"]),
            "product_count": int(r["product_count"]),
            "median_price_inr": _safe_float(r["median_price_inr"]),
            "avg_rating": _safe_float(r["avg_rating"]),
            "total_reviews": int(r["total_reviews"]) if pd.notna(r["total_reviews"]) else 0,
        }
        for _, r in brand_stats.iterrows()
    ]

    top_forms = [
        {"form": str(f), "count": int(c)}
        for f, c in sub.loc[sub["form"] != "Unknown", "form"].value_counts().head(8).items()
    ]

    # Sample up to 220 clean points for interactive price-vs-rating scatter chart
    scatter_df = sub.dropna(subset=["price_inr", "rating"]).copy()
    # Clip extreme top 2% outlier prices for readable visualization
    if len(scatter_df) > 20:
        cap = scatter_df["price_inr"].quantile(0.98)
        scatter_df = scatter_df[scatter_df["price_inr"] <= cap]
    if len(scatter_df) > 220:
        scatter_df = scatter_df.sample(220, random_state=42)

    scatter_points = [
        {
            "product_name": str(r["product_name"])[:65],
            "brand": str(r["brand"]),
            "website": str(r["website"]),
            "subcategory": str(r["subcategory"]),
            "price_inr": _safe_float(r["price_inr"]),
            "rating": _safe_float(r["rating"]),
            "review_count": int(r["review_count"]) if pd.notna(r["review_count"]) else 0,
            "price_tier": str(r["price_tier"]),
        }
        for _, r in scatter_df.iterrows()
    ]

    return {
        "matched": True,
        "country": country,
        "matched_categories": sorted(matched_cats),
        "total_products": int(len(sub)),
        "unique_brands": int(sub.loc[sub["brand"] != "Unknown", "brand"].nunique()),
        "avg_rating": _safe_float(sub["rating"].mean()),
        "price_summary": price_summary,
        "price_tiers": price_tiers,
        "platforms": platforms,
        "subcategories": subcategories,
        "top_brands": top_brands,
        "top_forms": top_forms,
        "scatter_points": scatter_points,
        "data_scope": "india_verified" if country == "India" else "usa_converted_inr_proxy",
        "source_file": "cosmetics_clean.csv",
    }


def analyze_customer_behavior(
    age_group: str = "18-25",
    gender: str = "All",
    category: str = "",
) -> dict[str, Any]:
    """Analyze buyer behavior segments (explicitly tagged as Global/US proxy)."""
    df = _load_data()["customers"]
    norm_age = _normalize_age_group(age_group)
    norm_gender = _normalize_gender(gender)

    seg = df.copy()
    applied_filters: list[str] = []
    if norm_age:
        seg = seg[seg["age_group"] == norm_age]
        applied_filters.append(f"age_group={norm_age}")
    if norm_gender:
        seg = seg[seg["gender"] == norm_gender]
        applied_filters.append(f"gender={norm_gender}")

    fallback_used = False
    if len(seg) < 30:
        fallback_used = True
        seg = df.copy()
        applied_filters = ["all_shoppers (segment too small)"]

    # Age group comparison chart across entire dataset
    age_order = ["18-25", "26-35", "36-45", "46-55", "56+"]
    age_comp = []
    for ag in age_order:
        part = df[df["age_group"] == ag]
        if len(part):
            age_comp.append(
                {
                    "age_group": ag,
                    "count": int(len(part)),
                    "discount_rate_pct": round(float(part["used_discount"].mean() * 100), 1),
                    "subscription_rate_pct": round(float(part["is_subscribed"].mean() * 100), 1),
                    "avg_spend_usd": _safe_float(part["purchase_amount_usd"].mean()),
                }
            )

    warnings = [
        "US-based fashion/apparel shopping dataset with USD prices. "
        "Use ONLY as a behavioral proxy (seasonality, frequency), NOT for Indian pricing.",
        "Known dataset artifact: in this synthetic Kaggle dataset, Discount/Promo/Subscription flags are 0% for Female rows and >60% for Male rows — do NOT conclude women never use discounts or subscriptions.",
    ]

    return {
        "matched": True,
        "applied_filters": applied_filters,
        "fallback_used": fallback_used,
        "segment_size": int(len(seg)),
        "total_dataset_size": int(len(df)),
        "discount_rate_pct": round(float(seg["used_discount"].mean() * 100), 1),
        "promo_rate_pct": round(float(seg["used_promo"].mean() * 100), 1),
        "subscription_rate_pct": round(float(seg["is_subscribed"].mean() * 100), 1),
        "avg_review_rating": _safe_float(seg["review_rating"].mean()),
        "avg_previous_purchases": _safe_float(seg["previous_purchases"].mean(), 1),
        "avg_purchase_amount_usd": _safe_float(seg["purchase_amount_usd"].mean()),
        "purchase_frequency": [
            {"frequency": str(k), "count": int(v)}
            for k, v in seg["frequency_of_purchases"].value_counts().items()
        ],
        "season_distribution": [
            {"season": str(k), "count": int(v)}
            for k, v in seg["season"].value_counts().items()
        ],
        "payment_methods": [
            {"method": str(k), "count": int(v)}
            for k, v in seg["payment_method"].value_counts().items()
        ],
        "shipping_types": [
            {"type": str(k), "count": int(v)}
            for k, v in seg["shipping_type"].value_counts().items()
        ],
        "age_comparison": age_comp,
        "data_scope": "global_us_proxy",
        "source_file": "customer_behavior_clean.csv",
        "warning": " ".join(warnings),
        "warnings": warnings,
    }


def analyze_macro_asi(location: str = "Delhi") -> dict[str, Any]:
    """Return Annual Survey of Industries (NCF & NFA, INR) macro trends for state + India."""
    df = _load_data()["macro"]
    state = _resolve_state(location)
    available_states = set(df["state"].unique())
    if state not in available_states:
        state = "India"

    def _metric_series(target_state: str, metric: str) -> dict[str, Any]:
        sub = df[(df["state"] == target_state) & (df["metric"] == metric)].sort_values("year")
        if sub.empty:
            return {"series": [], "latest_year": None, "latest_value_inr": None, "latest_yoy_pct": None, "avg_5y_yoy_pct": None}
        series = [
            {
                "year": int(r["year"]),
                "value_inr_crore": round(float(r["value_inr"]) / 1e7, 2),
                "yoy_growth_pct": _safe_float(r["yoy_growth_pct"], 1),
            }
            for _, r in sub.iterrows()
        ]
        last = sub.iloc[-1]
        last5 = sub.tail(5)["yoy_growth_pct"].dropna()
        return {
            "latest_year": int(last["year"]),
            "latest_value_inr_crore": round(float(last["value_inr"]) / 1e7, 2),
            "latest_yoy_pct": _safe_float(last["yoy_growth_pct"], 1),
            "avg_5y_yoy_pct": _safe_float(last5.mean(), 1) if len(last5) else None,
            "series": series[-15:],  # last 15 years for clean UI charts
        }

    return {
        "matched": True,
        "selected_state": state,
        "unit": "INR Crore (converted from raw INR)",
        "state_ncf": _metric_series(state, "NCF"),
        "india_ncf": _metric_series("India", "NCF"),
        "state_nfa": _metric_series(state, "NFA"),
        "india_nfa": _metric_series("India", "NFA"),
        "data_scope": "india_verified_macro",
        "source_file": "macro_asi_clean.csv",
    }


def analyze_trends() -> dict[str, Any]:
    """Return monthly fashion search/demand series and seasonality index."""
    df = _load_data()["trends"].sort_values("date").copy()
    df["date_str"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m")

    timeline = [
        {
            "date": str(r["date_str"]),
            "series_1": int(r["trend_series_1"]) if pd.notna(r["trend_series_1"]) else None,
            "series_2": int(r["trend_series_2"]) if pd.notna(r["trend_series_2"]) else None,
        }
        for _, r in df.iterrows()
    ]

    season = (
        df.groupby(["month", "month_name"])[["trend_series_1", "trend_series_2"]]
        .mean()
        .reset_index()
        .sort_values("month")
    )
    seasonality = [
        {
            "month": int(r["month"]),
            "month_name": str(r["month_name"]),
            "series_1_avg": _safe_float(r["trend_series_1"], 1),
            "series_2_avg": _safe_float(r["trend_series_2"], 1),
        }
        for _, r in season.iterrows()
    ]

    peak_s1 = season.sort_values("trend_series_1", ascending=False).head(3)["month_name"].tolist()
    low_s1 = season.sort_values("trend_series_1", ascending=True).head(3)["month_name"].tolist()

    return {
        "matched": True,
        "date_range": f"{df['date_str'].iloc[0]} to {df['date_str'].iloc[-1]}",
        "timeline": timeline,
        "seasonality": seasonality,
        "series_1_peak_months": peak_s1,
        "series_1_slow_months": low_s1,
        "data_scope": "unlabeled_fashion_trend_series",
        "source_file": "fashion_trends_clean.csv",
        "warning": "Raw time-series exports do not specify exact region/keyword; kept neutrally labeled as series_1 and series_2.",
    }


def run_market_analysis(
    idea: str,
    category: str,
    location: str,
    age_group: str = "18-25",
    gender: str = "All",
    platform: str = "Instagram",
    budget_inr: float = 200000.0,
) -> dict[str, Any]:
    """Run all 5 deterministic analytics modules and score verified dataset coverage."""
    delhi = analyze_delhi_market(category=category, location=location, idea=idea)
    competitors = analyze_competitors(category=category, country="India", idea=idea)
    customers = analyze_customer_behavior(age_group=age_group, gender=gender, category=category)
    macro = analyze_macro_asi(location=location)
    trends = analyze_trends()

    # Honest data coverage score (0–100)
    score = 0
    breakdown: dict[str, dict[str, Any]] = {}
    if competitors["matched"]:
        score += 35
        breakdown["competitors"] = {"points": 35, "max": 35, "status": "verified_match"}
    else:
        breakdown["competitors"] = {"points": 0, "max": 35, "status": "missing_direct_catalog"}

    if delhi["is_exact_location_match"] and delhi["matched"]:
        score += 25
        breakdown["local_density"] = {"points": 25, "max": 25, "status": "central_delhi_match"}
    elif delhi["matched"]:
        score += 10
        breakdown["local_density"] = {"points": 10, "max": 25, "status": "sector_benchmark_only"}
    else:
        breakdown["local_density"] = {"points": 5, "max": 25, "status": "broad_fallback"}
        score += 5

    score += 15
    breakdown["customer_behavior"] = {"points": 15, "max": 15, "status": "global_us_proxy"}
    score += 15
    breakdown["macro_asi"] = {"points": 15, "max": 15, "status": "india_verified_macro"}
    score += 10
    breakdown["trends"] = {"points": 10, "max": 10, "status": "unlabeled_series"}

    sources = [
        {"id": "D1", "file": "delhi_enterprises_clean.csv", "scope": "central_delhi_only", "matched": delhi["matched"]},
        {"id": "D2", "file": "cosmetics_clean.csv", "scope": "india_verified", "matched": competitors["matched"]},
        {"id": "D3", "file": "customer_behavior_clean.csv", "scope": "global_us_proxy", "matched": True},
        {"id": "D4", "file": "macro_asi_clean.csv", "scope": "india_verified_macro", "matched": True},
        {"id": "D5", "file": "fashion_trends_clean.csv", "scope": "unlabeled_fashion_trend_series", "matched": True},
    ]

    return {
        "inputs": {
            "idea": idea,
            "category": category,
            "location": location,
            "age_group": age_group,
            "gender": gender,
            "platform": platform,
            "budget_inr": budget_inr,
        },
        "data_coverage_score": score,
        "coverage_breakdown": breakdown,
        "modules": {
            "delhi_market": delhi,
            "competitors": competitors,
            "customer_behavior": customers,
            "macro_asi": macro,
            "trends": trends,
        },
        "sources": sources,
    }


if __name__ == "__main__":
    import json

    test_a = run_market_analysis(
        idea="Launch a minimalist skincare brand for young women via Instagram",
        category="Skincare",
        location="Delhi",
        age_group="18-25",
        gender="Female",
        platform="Instagram",
        budget_inr=200000,
    )
    print("=== TEST A: Skincare in Delhi (Women 18-25) ===")
    print("Coverage Score:", test_a["data_coverage_score"])
    print("Delhi matched:", test_a["modules"]["delhi_market"]["matched_businesses"], "| sector:", test_a["modules"]["delhi_market"]["matched_sector"])
    print("Competitors matched:", test_a["modules"]["competitors"]["matched"], "| products:", test_a["modules"]["competitors"].get("total_products"), "| median INR:", test_a["modules"]["competitors"].get("price_summary", {}).get("median"))
    print("Customer seg:", test_a["modules"]["customer_behavior"]["segment_size"], "| discount %:", test_a["modules"]["customer_behavior"]["discount_rate_pct"])

    test_b = run_market_analysis(
        idea="Launch a healthy cloud kitchen delivering high-protein meal bowls",
        category="Cloud Kitchen",
        location="Mumbai",
        age_group="26-35",
        gender="All",
        platform="Zomato/Swiggy",
        budget_inr=300000,
    )
    print("\n=== TEST B: Cloud Kitchen in Mumbai (26-35) ===")
    print("Coverage Score:", test_b["data_coverage_score"])
    print("Delhi exact location:", test_b["modules"]["delhi_market"]["is_exact_location_match"], "| sector:", test_b["modules"]["delhi_market"]["matched_sector"], "| count:", test_b["modules"]["delhi_market"]["matched_businesses"])
    print("Competitors matched:", test_b["modules"]["competitors"]["matched"], "| reason:", test_b["modules"]["competitors"].get("reason"))
    print("Macro state:", test_b["modules"]["macro_asi"]["selected_state"], "| latest NCF YoY:", test_b["modules"]["macro_asi"]["state_ncf"]["latest_yoy_pct"])
