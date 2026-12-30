"""Stage 5: Build the BizPilot AI RAG Knowledge Index (ChromaDB + all-MiniLM-L6-v2).

Converts cleaned datasets, ML cluster summaries, and curated India founder
playbooks into clean, metadata-tagged text chunks, writes an inspectable
JSONL file (data/processed/rag_documents.jsonl), embeds locally with
SentenceTransformer ('all-MiniLM-L6-v2'), and persists into models/chroma_db/.
"""

from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

import chromadb
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
import pandas as pd

from src.config import BASE_DIR, CHROMA_DIR, EMBEDDING_MODEL, MODELS_DIR, PROCESSED_DATA_DIR

PLAYBOOKS_DIR = BASE_DIR / "data" / "playbooks"
RAG_JSONL_PATH = PROCESSED_DATA_DIR / "rag_documents.jsonl"
COLLECTION_NAME = "bizpilot_knowledge"


def _add_doc(
    docs: list[dict[str, Any]],
    doc_id: str,
    text: str,
    *,
    domain: str,
    country: str,
    data_scope: str,
    source_file: str,
    category: str = "general",
    data_type: str = "verified_dataset",
) -> None:
    docs.append({
        "id": doc_id,
        "text": " ".join(text.strip().split()),
        "metadata": {
            "domain": domain,
            "country": country,
            "data_scope": data_scope,
            "source_file": source_file,
            "category": category,
            "data_type": data_type,
        },
    })


def _build_delhi_chunks(docs: list[dict[str, Any]]) -> None:
    df = pd.read_csv(PROCESSED_DATA_DIR / "delhi_enterprises_clean.csv", dtype={"pincode": str, "nic_code": str}, low_memory=False)
    clusters = pd.read_csv(PROCESSED_DATA_DIR / "delhi_pincode_clusters.csv", dtype={"pincode": str})

    # 1. Sector-level summaries across Central Delhi
    for sector, grp in df.groupby("sector_group"):
        top_pins = grp[grp["pincode"] != "UNKNOWN"]["pincode"].value_counts().head(5).to_dict()
        top_acts = grp["activity_description"].value_counts().head(3).to_dict()
        recent_cnt = int((grp["reg_year"].fillna(0) >= 2024).sum())
        slug = sector.lower().replace(" ", "_").replace("&", "and")
        text = (
            f"Central Delhi Business Density — Sector '{sector}': {len(grp):,} registered enterprises "
            f"({len(grp)/len(df)*100:.1f}% of Central Delhi dataset), with {recent_cnt:,} registered in 2024–2026. "
            f"Top pincodes: {', '.join(f'{k} ({v})' for k, v in top_pins.items())}. "
            f"Top NIC activities: {'; '.join(f'{k[:70]} ({v})' for k, v in top_acts.items())}. "
            f"Scope note: covers ONLY Central district in Delhi."
        )
        _add_doc(
            docs,
            f"delhi_sector_{slug}",
            text,
            domain="market",
            country="India",
            data_scope="central_delhi_only",
            source_file="delhi_enterprises_clean.csv",
            category=sector.lower(),
            data_type="verified_dataset",
        )

    # 2. Pincode cluster summaries + top 25 active pincode profiles
    for lbl, grp in clusters.groupby("cluster_label"):
        slug = lbl.lower().replace(" ", "_").replace("-", "_")
        pins = grp.sort_values("total_businesses", ascending=False)["pincode"].head(8).tolist()
        text = (
            f"Central Delhi Pincode Cluster '{lbl}' (K-Means ML insight): covers {len(grp)} pincodes, "
            f"averaging {grp['total_businesses'].mean():.1f} registered businesses, "
            f"{grp['recent_share_pct'].mean():.1f}% recent registrations (2024–2026), and "
            f"{grp['sector_diversity'].mean():.1f} active sectors. Representative pincodes: {', '.join(pins)}."
        )
        _add_doc(
            docs,
            f"delhi_cluster_{slug}",
            text,
            domain="market",
            country="India",
            data_scope="central_delhi_only",
            source_file="delhi_pincode_clusters.csv",
            category="location_intelligence",
            data_type="ml_cluster_summary",
        )

    for _, r in clusters.sort_values("total_businesses", ascending=False).head(25).iterrows():
        text = (
            f"Central Delhi Pincode {r['pincode']} ({r['cluster_label']}): {int(r['total_businesses']):,} total businesses, "
            f"{r['recent_share_pct']:.1f}% registered in 2024–2026, {int(r['sector_diversity'])} sectors active "
            f"(Beauty & Personal Care: {int(r['beauty_count'])}, Apparel & Textiles: {int(r['apparel_count'])}, Food & Hospitality: {int(r['food_count'])})."
        )
        _add_doc(
            docs,
            f"delhi_pin_{r['pincode']}",
            text,
            domain="market",
            country="India",
            data_scope="central_delhi_only",
            source_file="delhi_pincode_clusters.csv",
            category="location_intelligence",
            data_type="verified_dataset",
        )


def _build_cosmetics_chunks(docs: list[dict[str, Any]], metrics: dict[str, Any]) -> None:
    df = pd.read_csv(PROCESSED_DATA_DIR / "cosmetics_clean.csv", low_memory=False)
    ind = df[df["country"] == "India"].copy()

    # 1. Category-level India summaries
    for cat, grp in ind.groupby("category"):
        priced = grp["price_inr"].dropna()
        plats = grp["website"].value_counts().to_dict()
        brands = grp[grp["brand"] != "Unknown"]["brand"].value_counts().head(6).to_dict()
        text = (
            f"India E-Commerce Beauty Category '{cat}': {len(grp):,} products across {grp['brand'].nunique():,} brands. "
            f"Price INR — Q25: ₹{priced.quantile(0.25):.0f}, Median: ₹{priced.median():.0f}, Q75: ₹{priced.quantile(0.75):.0f}, Mean: ₹{priced.mean():.0f}. "
            f"Average rating: {grp['rating'].mean():.2f}/5. "
            f"Platforms: {', '.join(f'{k} ({v})' for k, v in plats.items())}. "
            f"Top brands by SKU count: {', '.join(f'{k} ({v})' for k, v in brands.items())}."
        )
        _add_doc(
            docs,
            f"cosmetics_ind_cat_{cat}",
            text,
            domain="competitor",
            country="India",
            data_scope="india_verified",
            source_file="cosmetics_clean.csv",
            category=cat,
            data_type="verified_dataset",
        )

    # 2. Subcategory-level India summaries (top 30 subcategories by count)
    for (cat, subcat), grp in ind.groupby(["category", "subcategory"]):
        if len(grp) < 15:
            continue
        priced = grp["price_inr"].dropna()
        if priced.empty:
            continue
        top_brands = grp[grp["brand"] != "Unknown"]["brand"].value_counts().head(4).index.tolist()
        slug = f"{cat}_{subcat}".replace(" ", "_").replace("/", "_")[:50]
        text = (
            f"India {cat.title()} Subcategory '{subcat}': {len(grp)} products, "
            f"median price ₹{priced.median():.0f} (IQR ₹{priced.quantile(0.25):.0f}–₹{priced.quantile(0.75):.0f}), "
            f"avg rating {grp['rating'].mean():.2f}/5. Top brands: {', '.join(top_brands)}."
        )
        _add_doc(
            docs,
            f"cosmetics_ind_sub_{slug}",
            text,
            domain="competitor",
            country="India",
            data_scope="india_verified",
            source_file="cosmetics_clean.csv",
            category=cat,
            data_type="verified_dataset",
        )

    # 3. ML Price Positioning & Value-Gap Insights
    cp = metrics.get("cosmetics_price_model", {})
    if cp:
        wm = cp["winner_metrics"]
        gaps = cp.get("top_value_gaps", [])[:5]
        gap_txt = "; ".join(
            f"{g['brand']} ({g['category']}, {g['website']}) at ₹{g['actual_price_inr']:.0f} vs expected ₹{g['expected_price_inr']:.0f}"
            for g in gaps
        )
        text = (
            f"ML Price Positioning Benchmark (Random Forest, Test R² log={wm['test_r2_log']}, Median APE={wm['test_median_ape_pct']}%): "
            f"Identified {cp['value_gap_count']} India products rated >=4.3 with >=20 reviews priced >=25% below model-expected price. "
            f"Examples: {gap_txt}. Caveat: raw pack sizes (e.g., travel minis) are not yet normalized to price/ml."
        )
        _add_doc(
            docs,
            "cosmetics_ml_value_gaps",
            text,
            domain="competitor",
            country="India",
            data_scope="india_verified",
            source_file="model_metrics.json",
            category="skincare",
            data_type="ml_cluster_summary",
        )


def _build_customer_chunks(docs: list[dict[str, Any]], metrics: dict[str, Any]) -> None:
    df = pd.read_csv(PROCESSED_DATA_DIR / "customer_behavior_clean.csv")
    for ag, grp in df.groupby("age_group"):
        freqs = grp["frequency_of_purchases"].value_counts().head(3).to_dict()
        seasons = grp["season"].value_counts().head(2).to_dict()
        pays = grp["payment_method"].value_counts().head(3).to_dict()
        text = (
            f"Customer Behavior Segment Age {ag} (Global/US Fashion Proxy, n={len(grp)}): "
            f"avg review rating {grp['review_rating'].mean():.2f}/5, avg prior purchases {grp['previous_purchases'].mean():.1f}. "
            f"Top purchase cadences: {', '.join(f'{k} ({v})' for k, v in freqs.items())}. "
            f"Peak seasons: {', '.join(f'{k} ({v})' for k, v in seasons.items())}. "
            f"Top payments: {', '.join(f'{k} ({v})' for k, v in pays.items())}. "
            f"Warning: US USD dataset (proxy only, not Indian pricing); discount/subscription flags carry a synthetic gender artifact."
        )
        _add_doc(
            docs,
            f"customer_age_{ag}",
            text,
            domain="customer",
            country="Global Proxy",
            data_scope="global_us_proxy",
            source_file="customer_behavior_clean.csv",
            category="customer_segments",
            data_type="verified_dataset",
        )

    for p in metrics.get("customer_segmentation", {}).get("personas", []):
        text = (
            f"ML Customer Persona '{p['persona_name']}' (K-Means Cluster {p['cluster_id']}, {p['share_pct']}% of {3900} shoppers, Global Proxy): "
            f"avg age {p['avg_age']}, avg spend ${p['avg_spend_usd']:.2f} USD, avg prior purchases {p['avg_previous_purchases']}, "
            f"avg purchase gap {p['avg_purchase_gap_days']} days, top category {p['top_category']}, peak season {p['top_season']}."
        )
        _add_doc(
            docs,
            f"customer_persona_{p['cluster_id']}",
            text,
            domain="customer",
            country="Global Proxy",
            data_scope="global_us_proxy",
            source_file="model_metrics.json",
            category="customer_segments",
            data_type="ml_cluster_summary",
        )


def _build_macro_and_trend_chunks(docs: list[dict[str, Any]], forecasts: dict[str, Any]) -> None:
    macro = pd.read_csv(PROCESSED_DATA_DIR / "macro_asi_clean.csv")
    for state, grp in macro[macro["metric"] == "NCF"].groupby("state"):
        grp = grp.sort_values("year")
        last = grp.iloc[-1]
        last5 = grp.tail(5)["yoy_growth_pct"].dropna()
        slug = state.lower().replace(" ", "_").replace("&", "and")
        text = (
            f"India Macro Industrial Indicator (ASI NCF) for {state}: latest year {int(last['year'])}, "
            f"value ₹{last['value_inr']/1e7:,.2f} Crore, latest YoY growth {last['yoy_growth_pct']:.1f}% "
            f"(5-year avg YoY: {last5.mean():.1f}% if available). Covers All Industries combined."
        )
        _add_doc(
            docs,
            f"macro_ncf_{slug}",
            text,
            domain="macro",
            country="India",
            data_scope="india_verified_macro",
            source_file="macro_asi_clean.csv",
            category="macro_economy",
            data_type="verified_dataset",
        )

    trends = pd.read_csv(PROCESSED_DATA_DIR / "fashion_trends_clean.csv")
    season = trends.groupby(["month", "month_name"])[["trend_series_1", "trend_series_2"]].mean().reset_index()
    peak1 = season.sort_values("trend_series_1", ascending=False).head(3)["month_name"].tolist()
    low1 = season.sort_values("trend_series_1", ascending=True).head(3)["month_name"].tolist()
    s1_win = forecasts["series"]["trend_series_1"]
    f_pts = ", ".join(f"{x['date']}: {x['forecast']}" for x in s1_win["forecast_12m"][:6])
    text = (
        f"Fashion Monthly Demand & 12-Month Holt-Winters Forecast ({s1_win['winner']}, backtest MAPE {s1_win['winner_metrics']['backtest_mape_pct']}%): "
        f"Peak seasonality months in series_1 are {', '.join(peak1)}; slowest months are {', '.join(low1)}. "
        f"Next 6 forecasted months (2026-12 onward): {f_pts}. "
        f"Caveat: raw trend exports are unlabeled by region/keyword."
    )
    _add_doc(
        docs,
        "fashion_trend_seasonality_forecast",
        text,
        domain="trend",
        country="Unlabeled",
        data_scope="unlabeled_fashion_trend_series",
        source_file="fashion_forecast.json",
        category="fashion",
        data_type="ml_cluster_summary",
    )


def _build_playbook_chunks(docs: list[dict[str, Any]]) -> None:
    for md_file in sorted(PLAYBOOKS_DIR.glob("*.md")):
        raw = md_file.read_text(encoding="utf-8")
        sections = [s.strip() for s in raw.split("\n## ") if s.strip()]
        for idx, sec in enumerate(sections):
            clean_sec = sec if sec.startswith("#") else f"## {sec}"
            _add_doc(
                docs,
                f"playbook_{md_file.stem}_{idx}",
                f"[{md_file.name}] {clean_sec}",
                domain="playbook",
                country="India",
                data_scope="curated_india_playbook",
                source_file=md_file.name,
                category="founder_playbook",
                data_type="curated_guide",
            )


def build_rag_index(from_jsonl: bool = False) -> dict[str, Any]:
    if from_jsonl and RAG_JSONL_PATH.exists():
        docs = [
            json.loads(line)
            for line in RAG_JSONL_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    else:
        metrics = json.loads((MODELS_DIR / "model_metrics.json").read_text(encoding="utf-8"))
        forecasts = json.loads((MODELS_DIR / "fashion_forecast.json").read_text(encoding="utf-8"))

        docs = []
        _build_delhi_chunks(docs)
        _build_cosmetics_chunks(docs, metrics)
        _build_customer_chunks(docs, metrics)
        _build_macro_and_trend_chunks(docs, forecasts)
        _build_playbook_chunks(docs)

        # Save inspectable JSONL
        RAG_JSONL_PATH.parent.mkdir(parents=True, exist_ok=True)
        with RAG_JSONL_PATH.open("w", encoding="utf-8") as f:
            for d in docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")

    # Embed locally with lightweight ONNX MiniLM-L6-v2 (no PyTorch!) and rebuild ChromaDB collection
    ef = ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])
    texts = [d["text"] for d in docs]
    embeddings = [list(map(float, vec)) for vec in ef(texts)]

    if CHROMA_DIR.exists():
        shutil.rmtree(CHROMA_DIR)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine", "embedding_model": f"onnx:{EMBEDDING_MODEL}"},
    )

    collection.add(
        ids=[d["id"] for d in docs],
        documents=texts,
        metadatas=[d["metadata"] for d in docs],
        embeddings=embeddings,
    )

    by_domain = dict(Counter(d["metadata"]["domain"] for d in docs))
    by_scope = dict(Counter(d["metadata"]["data_scope"] for d in docs))
    return {
        "total_chunks": len(docs),
        "collection_name": COLLECTION_NAME,
        "chroma_count": collection.count(),
        "embedding_model": EMBEDDING_MODEL,
        "jsonl_path": str(RAG_JSONL_PATH),
        "chroma_dir": str(CHROMA_DIR),
        "by_domain": by_domain,
        "by_data_scope": by_scope,
    }


if __name__ == "__main__":
    import sys

    use_jsonl = "--from-jsonl" in sys.argv
    summary = build_rag_index(from_jsonl=use_jsonl)
    print("=== STAGE 5: CHROMADB RAG INDEX BUILT ===")
    print(json.dumps(summary, indent=2))
