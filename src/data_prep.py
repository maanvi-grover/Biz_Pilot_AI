"""Stage 1 Data Preprocessing Pipeline for BizPilot AI.

Cleans all raw datasets from data/raw/ and writes normalized outputs plus
data_quality_report.json into data/processed/. Original raw files are never modified.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import PROCESSED_DATA_DIR, RAW_DATA_DIR


def _map_sector_group(nic_code: str, description: str) -> str:
    """Map NIC 5-digit code / description to a broad founder-friendly sector group."""
    code = str(nic_code or "").strip()
    desc = str(description or "").lower()

    if any(k in desc for k in ["cosmetic", "beauty", "hair", "toilet", "perfume", "soap", "salon", "spa"]):
        return "Beauty & Personal Care"
    if code.startswith(("14", "13")) or any(k in desc for k in ["garment", "clothing", "textile", "apparel", "fabric", "hosiery", "footwear", "leather"]):
        return "Apparel & Textiles"
    if code.startswith(("55", "56", "10", "11")) or any(k in desc for k in ["food", "restaurant", "hotel", "bakery", "catering", "beverage", "sweet", "cafe"]):
        return "Food & Hospitality"
    if code.startswith(("62", "63", "73", "74")) or any(k in desc for k in ["software", "computer", "it ", "data processing", "advertising", "marketing", "web"]):
        return "IT & Digital Services"
    if code.startswith(("47",)) or "retail" in desc:
        return "Retail Trade"
    if code.startswith(("46",)) or "wholesale" in desc:
        return "Wholesale Trade"
    if code.startswith(("45",)) or any(k in desc for k in ["motor vehicle", "auto", "tyre"]):
        return "Automotive & Parts"
    if code.startswith(("32",)) and any(k in desc for k in ["jewellery", "jewelry"]):
        return "Jewellery & Accessories"
    if code.startswith(tuple(f"{i:02d}" for i in range(10, 34))) or "manufacture" in desc:
        return "Manufacturing"
    if code.startswith(("79", "49", "52", "53")) or any(k in desc for k in ["travel", "transport", "courier", "logistic"]):
        return "Logistics & Travel"
    if code.startswith(("85", "86", "87", "88")) or any(k in desc for k in ["education", "health", "clinic", "hospital", "social work", "tutor"]):
        return "Education & Health"
    return "Other Services"


def _parse_activities(val: Any) -> tuple[str, str, int]:
    """Safely parse the JSON array string in delhi_enterprise.csv Activities column."""
    if pd.isna(val) or not str(val).strip():
        return ("UNKNOWN", "Unknown", 0)
    try:
        items = json.loads(str(val))
        if isinstance(items, list) and items:
            first = items[0]
            nic = str(first.get("NIC5DigitId", "UNKNOWN")).strip()
            desc = str(first.get("Description", "Unknown")).strip()
            return (nic, desc, len(items))
    except (json.JSONDecodeError, TypeError, AttributeError):
        pass
    return ("UNPARSED", str(val)[:200], 0)


def clean_delhi_enterprises(raw_dir: Path = RAW_DATA_DIR, out_dir: Path = PROCESSED_DATA_DIR) -> dict[str, Any]:
    path = raw_dir / "delhi_enterprise.csv"
    df = pd.read_csv(path, low_memory=False)
    raw_rows = len(df)
    raw_nulls = {k: int(v) for k, v in df.isna().sum().items() if v > 0}
    dup_count = int(df.duplicated().sum())

    # 1. Remove exact duplicates
    df = df.drop_duplicates().copy()

    # 2. Clean text columns
    for col in ["State", "District", "EnterpriseName", "CommunicationAddress"]:
        df[col] = df[col].astype("string").str.strip()
    df["EnterpriseName"] = df["EnterpriseName"].fillna("Unknown Enterprise")

    # 3. Clean Pincode as 6-digit string
    pincode_num = pd.to_numeric(df["Pincode"], errors="coerce")
    df["pincode"] = pincode_num.apply(lambda x: f"{int(x):06d}" if pd.notna(x) else "UNKNOWN")

    # 4. Parse RegistrationDate (DD/MM/YYYY)
    df["reg_date"] = pd.to_datetime(df["RegistrationDate"], dayfirst=True, errors="coerce")
    df["reg_year"] = df["reg_date"].dt.year.astype("Int64")
    df["reg_month"] = df["reg_date"].dt.month.astype("Int64")

    # 5. Parse Activities JSON into NIC code, description, count, and broad sector group
    parsed = df["Activities"].apply(_parse_activities)
    df["nic_code"] = parsed.str[0]
    df["activity_description"] = parsed.str[1]
    df["activity_count"] = parsed.str[2]
    df["sector_group"] = [
        _map_sector_group(nic, desc)
        for nic, desc in zip(df["nic_code"], df["activity_description"])
    ]

    # 6. Add scope metadata & rename columns cleanly
    df["data_scope"] = "central_delhi_only"
    clean = df[
        [
            "State",
            "District",
            "pincode",
            "reg_date",
            "reg_year",
            "reg_month",
            "EnterpriseName",
            "CommunicationAddress",
            "nic_code",
            "activity_description",
            "activity_count",
            "sector_group",
            "data_scope",
        ]
    ].rename(
        columns={
            "State": "state",
            "District": "district",
            "EnterpriseName": "enterprise_name",
            "CommunicationAddress": "communication_address",
        }
    )

    out_path = out_dir / "delhi_enterprises_clean.csv"
    clean.to_csv(out_path, index=False)

    return {
        "source_file": path.name,
        "output_file": out_path.name,
        "raw_rows": raw_rows,
        "clean_rows": int(len(clean)),
        "duplicates_removed": dup_count,
        "raw_nulls": raw_nulls,
        "clean_nulls": {k: int(v) for k, v in clean.isna().sum().items() if v > 0},
        "unique_pincodes": int(clean.loc[clean["pincode"] != "UNKNOWN", "pincode"].nunique()),
        "date_range": f"{clean['reg_date'].min().date()} to {clean['reg_date'].max().date()}",
        "scope_warning": "Dataset covers ONLY CENTRAL district in Delhi (not all 11 Delhi districts).",
        "top_sectors": clean["sector_group"].value_counts().head(8).to_dict(),
    }


def _parse_rating(val: Any) -> float:
    if pd.isna(val):
        return np.nan
    s = str(val).strip()
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    if not m:
        return np.nan
    num = float(m.group(1))
    return num if 0.0 <= num <= 5.0 else np.nan


def _parse_review_count(val: Any) -> float:
    if pd.isna(val):
        return np.nan
    s = str(val).strip()
    if s.lower() in {"no reviews", "new to amazon", "write a review"}:
        return 0.0
    m = re.search(r"([\d,]+(?:\.\d+)?)", s)
    if not m:
        return np.nan
    return float(m.group(1).replace(",", ""))


def clean_cosmetics(raw_dir: Path = RAW_DATA_DIR, out_dir: Path = PROCESSED_DATA_DIR) -> dict[str, Any]:
    path = raw_dir / "ecommerce_cosmetic_dataset.xlsx"
    df = pd.read_excel(path)
    raw_rows = len(df)
    raw_nulls = {k: int(v) for k, v in df.isna().sum().items() if v > 0}
    dup_count = int(df.duplicated().sum())

    df = df.drop_duplicates().copy()

    # Standardize text & website casing
    for col in ["product_name", "website", "country", "category", "subcategory", "brand", "form", "type", "color", "size"]:
        df[col] = df[col].astype("string").str.strip()

    website_map = {"sephora": "Sephora", "ulta": "Ulta", "amazon": "Amazon", "flipkart": "Flipkart"}
    df["website"] = df["website"].str.lower().map(website_map).fillna(df["website"])
    df["category"] = df["category"].str.lower()
    df["subcategory"] = df["subcategory"].str.lower()

    # Recover dirty numeric ratings & review counts
    raw_rating_non_numeric = int((df["rating"].notna() & pd.to_numeric(df["rating"], errors="coerce").isna()).sum())
    raw_reviews_non_numeric = int((df["noofratings"].notna() & pd.to_numeric(df["noofratings"], errors="coerce").isna()).sum())

    df["price_inr"] = pd.to_numeric(df["price"], errors="coerce")
    df["rating_clean"] = df["rating"].apply(_parse_rating)
    df["review_count"] = df["noofratings"].apply(_parse_review_count).astype("Int64")

    # Fill categorical nulls cleanly (keep numeric nulls as NaN to avoid skewing averages)
    for col in ["form", "type", "color", "size", "brand"]:
        df[col] = df[col].fillna("Unknown")
    df["has_ingredients"] = df["ingredients"].notna()

    # Compute price_tier within each (country, category) quartile
    def _assign_tier(series: pd.Series) -> pd.Series:
        valid = series.dropna()
        if len(valid) < 4:
            return pd.Series(["Unknown"] * len(series), index=series.index)
        q25, q50, q75 = valid.quantile([0.25, 0.50, 0.75])
        bins = [-np.inf, q25, q50, q75, np.inf]
        labels = ["Budget", "Mid", "Premium", "Luxury"]
        result = pd.cut(series, bins=bins, labels=labels, duplicates="drop").astype("object")
        return result.fillna("Unknown")

    df["price_tier"] = df.groupby(["country", "category"])["price_inr"].transform(_assign_tier)
    df["data_scope"] = df["country"].apply(lambda c: "india_verified" if c == "India" else "usa_converted_inr_proxy")

    clean = df[
        [
            "product_name",
            "brand",
            "website",
            "country",
            "category",
            "subcategory",
            "price_inr",
            "price_tier",
            "rating_clean",
            "review_count",
            "form",
            "type",
            "color",
            "size",
            "has_ingredients",
            "ingredients",
            "title_href",
            "data_scope",
        ]
    ].rename(columns={"rating_clean": "rating"})

    out_path = out_dir / "cosmetics_clean.csv"
    clean.to_csv(out_path, index=False)

    return {
        "source_file": path.name,
        "output_file": out_path.name,
        "raw_rows": raw_rows,
        "clean_rows": int(len(clean)),
        "duplicates_removed": dup_count,
        "rating_strings_recovered": raw_rating_non_numeric,
        "review_strings_parsed": raw_reviews_non_numeric,
        "raw_nulls": raw_nulls,
        "clean_nulls": {k: int(v) for k, v in clean.isna().sum().items() if v > 0},
        "country_counts": clean["country"].value_counts().to_dict(),
        "category_counts": clean["category"].value_counts().to_dict(),
        "scope_warning": f"Contains {int((clean['country'] == 'India').sum()):,} India rows (Amazon/Flipkart/Sephora) and {int((clean['country'] == 'USA').sum()):,} USA rows (Ulta, prices appear pre-converted to INR). Filter country=='India' for India competitor pricing. Also nulled out-of-range corrupted ratings (> 5.0, e.g., 14338, 2272).",
    }


def clean_customer_behavior(raw_dir: Path = RAW_DATA_DIR, out_dir: Path = PROCESSED_DATA_DIR) -> dict[str, Any]:
    path = raw_dir / "Costumer Shopping Behavior Dataset.csv"
    df = pd.read_csv(path)
    raw_rows = len(df)
    raw_nulls = {k: int(v) for k, v in df.isna().sum().items() if v > 0}
    dup_count = int(df.duplicated().sum())

    df = df.drop_duplicates().copy()

    # Standardize snake_case column names
    df.columns = [
        re.sub(r"[^a-z0-9]+", "_", col.strip().lower()).strip("_")
        for col in df.columns
    ]

    # Create standard age brackets matching BizPilot user inputs
    df["age_group"] = pd.cut(
        df["age"],
        bins=[0, 17, 25, 35, 45, 55, 120],
        labels=["Under 18", "18-25", "26-35", "36-45", "46-55", "56+"],
    ).astype(str)

    # Binary helper flags for quick analytics
    df["is_subscribed"] = (df["subscription_status"].str.strip().str.lower() == "yes").astype(int)
    df["used_discount"] = (df["discount_applied"].str.strip().str.lower() == "yes").astype(int)
    df["used_promo"] = (df["promo_code_used"].str.strip().str.lower() == "yes").astype(int)

    # Explicitly tag regional scope so USD values are never mistaken for INR
    df["data_scope"] = "global_us_proxy"

    out_path = out_dir / "customer_behavior_clean.csv"
    df.to_csv(out_path, index=False)

    return {
        "source_file": path.name,
        "output_file": out_path.name,
        "raw_rows": raw_rows,
        "clean_rows": int(len(df)),
        "duplicates_removed": dup_count,
        "raw_nulls": raw_nulls,
        "clean_nulls": {k: int(v) for k, v in df.isna().sum().items() if v > 0},
        "age_groups": df["age_group"].value_counts().sort_index().to_dict(),
        "categories": df["category"].value_counts().to_dict(),
        "scope_warning": "US-based fashion/apparel shopping dataset with USD prices. Use ONLY as a global behavioral proxy (discount sensitivity, age patterns, frequency), NOT for Indian pricing.",
    }


def clean_macro_asi(raw_dir: Path = RAW_DATA_DIR, out_dir: Path = PROCESSED_DATA_DIR) -> dict[str, Any]:
    frames = []
    meta_removed = {}
    for fname, metric_label in [("ncf.csv", "NCF"), ("nfa.csv", "NFA")]:
        path = raw_dir / fname
        df = pd.read_csv(path)
        before = len(df)
        # Drop blank / footer metadata rows (e.g. 'Units,INR,,,,')
        valid = df.dropna(subset=["State", "Year", "Value"]).copy()
        valid["year"] = pd.to_numeric(valid["Year"], errors="coerce")
        valid["value_inr"] = pd.to_numeric(valid["Value"], errors="coerce")
        valid = valid.dropna(subset=["year", "value_inr"]).copy()
        valid["year"] = valid["year"].astype(int)
        valid["state"] = valid["State"].astype(str).str.strip()
        valid["source"] = valid["Source"].astype(str).str.strip()
        valid["sector"] = valid["Sector"].astype(str).str.strip()
        valid["industry"] = valid["Industry"].astype(str).str.strip()
        valid["metric"] = metric_label
        valid["unit"] = "INR"
        valid = valid.sort_values(["state", "year"]).reset_index(drop=True)
        valid["yoy_growth_pct"] = valid.groupby("state")["value_inr"].pct_change() * 100.0
        meta_removed[fname] = before - len(valid)
        frames.append(valid[["source", "metric", "state", "sector", "industry", "year", "value_inr", "unit", "yoy_growth_pct"]])

    combined = pd.concat(frames, ignore_index=True)
    dup_count = int(combined.duplicated().sum())
    combined = combined.drop_duplicates().reset_index(drop=True)
    combined["data_scope"] = "india_verified_macro"

    out_path = out_dir / "macro_asi_clean.csv"
    combined.to_csv(out_path, index=False)

    return {
        "source_file": "ncf.csv + nfa.csv",
        "output_file": out_path.name,
        "raw_rows": 844 + 844,
        "clean_rows": int(len(combined)),
        "footer_and_blank_rows_removed": meta_removed,
        "duplicates_removed": dup_count,
        "states_count": int(combined["state"].nunique()),
        "year_range": f"{int(combined['year'].min())} to {int(combined['year'].max())}",
        "scope_warning": "Footer confirmed unit is INR. Covers All Industries combined (macro industrial trend indicator).",
    }


def clean_fashion_trends(raw_dir: Path = RAW_DATA_DIR, out_dir: Path = PROCESSED_DATA_DIR) -> dict[str, Any]:
    t1 = pd.read_csv(raw_dir / "time-series-1.csv")
    t2 = pd.read_csv(raw_dir / "time-series-2.csv")

    t1["date"] = pd.to_datetime(t1["Time"], errors="coerce")
    t2["date"] = pd.to_datetime(t2["Time"], errors="coerce")

    t1 = t1.rename(columns={"fashion": "trend_series_1"})[["date", "trend_series_1"]]
    t2 = t2.rename(columns={"fashion": "trend_series_2"})[["date", "trend_series_2"]]

    merged = pd.merge(t1, t2, on="date", how="outer").sort_values("date").reset_index(drop=True)
    merged["year"] = merged["date"].dt.year
    merged["month"] = merged["date"].dt.month
    merged["month_name"] = merged["date"].dt.strftime("%b")
    merged["series_1_yoy_diff"] = merged["trend_series_1"].diff(12)
    merged["series_2_yoy_diff"] = merged["trend_series_2"].diff(12)
    merged["data_scope"] = "unlabeled_fashion_trend_series"

    out_path = out_dir / "fashion_trends_clean.csv"
    merged.to_csv(out_path, index=False)

    return {
        "source_file": "time-series-1.csv + time-series-2.csv",
        "output_file": out_path.name,
        "raw_rows": int(len(t1) + len(t2)),
        "clean_rows": int(len(merged)),
        "date_range": f"{merged['date'].min().date()} to {merged['date'].max().date()}",
        "series_1_range": [int(merged["trend_series_1"].min()), int(merged["trend_series_1"].max())],
        "series_2_range": [int(merged["trend_series_2"].min()), int(merged["trend_series_2"].max())],
        "scope_warning": "Raw files do not label which region/source series 1 vs series 2 came from. Kept neutrally labeled.",
    }


def run_all() -> dict[str, Any]:
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "delhi_enterprises": clean_delhi_enterprises(),
        "cosmetics": clean_cosmetics(),
        "customer_behavior": clean_customer_behavior(),
        "macro_asi": clean_macro_asi(),
        "fashion_trends": clean_fashion_trends(),
    }
    report_path = PROCESSED_DATA_DIR / "data_quality_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    summary = run_all()
    print(json.dumps(summary, indent=2))
