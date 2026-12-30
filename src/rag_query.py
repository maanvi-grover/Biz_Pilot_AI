"""Stage 6: RAG Query & Citation Retrieval Pipeline for BizPilot AI.

Queries the persisted ChromaDB collection ('bizpilot_knowledge') using
SentenceTransformer ('all-MiniLM-L6-v2') with strict metadata filtering so
non-beauty businesses never retrieve unrelated skincare/cosmetic competitors.
Returns deduplicated chunks with [S1], [S2], ... citation IDs and scope badges.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import chromadb
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from src.config import CHROMA_DIR

COLLECTION_NAME = "bizpilot_knowledge"

_SCOPE_BADGES = {
    "india_verified": "India Verified",
    "india_verified_macro": "India Macro Verified",
    "central_delhi_only": "Central Delhi Only",
    "curated_india_playbook": "Curated India Playbook",
    "global_us_proxy": "Global Proxy (US USD)",
    "unlabeled_fashion_trend_series": "Unlabeled Trend Series",
}


def _is_beauty_category(category: str, idea: str = "") -> bool:
    txt = f"{category} {idea}".lower()
    return any(
        k in txt
        for k in [
            "skincare", "skin care", "cosmetic", "beauty", "makeup",
            "haircare", "hair care", "serum", "moisturizer", "sunscreen",
            "lips", "eyes", "face", "body", "perfume", "soap",
        ]
    )


def _is_fashion_category(category: str, idea: str = "") -> bool:
    txt = f"{category} {idea}".lower()
    return any(k in txt for k in ["fashion", "clothing", "apparel", "garment", "streetwear", "ethnic", "boutique", "footwear"])


@lru_cache(maxsize=1)
def _get_embedder() -> ONNXMiniLM_L6_V2:
    return ONNXMiniLM_L6_V2()


@lru_cache(maxsize=1)
def _get_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_collection(name=COLLECTION_NAME)


def _fallback_jsonl_query(
    query_text: str,
    *,
    where: dict[str, Any] | None = None,
    n_results: int = 3,
) -> list[dict[str, Any]]:
    """Lightweight keyword fallback over rag_documents.jsonl if ONNX runtime fails."""
    import json
    from src.config import PROCESSED_DATA_DIR

    jsonl_path = PROCESSED_DATA_DIR / "rag_documents.jsonl"
    if not jsonl_path.exists():
        return []
    q_words = {w for w in query_text.lower().split() if len(w) > 2}
    scored = []
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        meta = d.get("metadata", {})
        if where:
            if "domain" in where:
                dv = where["domain"]
                if isinstance(dv, dict) and "$ne" in dv:
                    if meta.get("domain") == dv["$ne"]:
                        continue
                elif meta.get("domain") != dv:
                    continue
            if "$and" in where:
                skip = False
                for cond in where["$and"]:
                    for k, v in cond.items():
                        if meta.get(k) != v:
                            skip = True
                if skip:
                    continue
        txt_l = d["text"].lower()
        overlap = sum(1 for w in q_words if w in txt_l)
        scope = str(meta.get("data_scope", "unknown"))
        scored.append((overlap, {
            "doc_id": d["id"],
            "text": d["text"],
            "domain": meta.get("domain"),
            "country": meta.get("country"),
            "data_scope": scope,
            "scope_badge": _SCOPE_BADGES.get(scope, scope),
            "source_file": meta.get("source_file"),
            "category": meta.get("category"),
            "data_type": meta.get("data_type"),
            "similarity_score": round(min(0.95, 0.35 + overlap * 0.1), 4),
        }))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:n_results]]


def _query_domain(
    query_text: str,
    *,
    where: dict[str, Any] | None = None,
    n_results: int = 3,
) -> list[dict[str, Any]]:
    try:
        embedder = _get_embedder()
        col = _get_collection()
        vec = [list(map(float, v)) for v in embedder([query_text])]
    except Exception:
        return _fallback_jsonl_query(query_text, where=where, n_results=n_results)

    kwargs: dict[str, Any] = {
        "query_embeddings": vec,
        "n_results": n_results,
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where

    res = col.query(**kwargs)
    hits: list[dict[str, Any]] = []
    ids = res.get("ids", [[]])[0]
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    dists = res.get("distances", [[]])[0]

    for doc_id, text, meta, dist in zip(ids, docs, metas, dists):
        sim = round(max(0.0, 1.0 - float(dist)), 4)
        scope = str(meta.get("data_scope", "unknown"))
        hits.append({
            "doc_id": doc_id,
            "text": text,
            "domain": meta.get("domain"),
            "country": meta.get("country"),
            "data_scope": scope,
            "scope_badge": _SCOPE_BADGES.get(scope, scope),
            "source_file": meta.get("source_file"),
            "category": meta.get("category"),
            "data_type": meta.get("data_type"),
            "similarity_score": sim,
        })
    return hits


def _assign_citations(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    cited: list[dict[str, Any]] = []
    for h in hits:
        if h["doc_id"] in seen:
            continue
        seen.add(h["doc_id"])
        idx = len(cited) + 1
        cited.append({
            "citation_id": f"S{idx}",
            **h,
        })
    return cited


def retrieve_for_launch_plan(
    *,
    idea: str,
    category: str,
    location: str,
    age_group: str = "18-25",
    platform: str = "Instagram",
) -> list[dict[str, Any]]:
    """Run targeted multi-domain RAG retrieval for a full business launch plan."""
    is_beauty = _is_beauty_category(category, idea)
    is_fashion = _is_fashion_category(category, idea)

    raw_hits: list[dict[str, Any]] = []

    # 1. Market & Location Density
    raw_hits.extend(_query_domain(
        f"{category} {idea} registered enterprises business density pincodes {location}",
        where={"domain": "market"},
        n_results=3,
    ))

    # 2. Competitors (STRICTLY gated to beauty/cosmetics so Food/SaaS stays clean)
    if is_beauty:
        raw_hits.extend(_query_domain(
            f"India {category} {idea} pricing brands products Amazon Flipkart Sephora",
            where={"$and": [{"domain": "competitor"}, {"country": "India"}]},
            n_results=3,
        ))

    # 3. Customer Behavior & Personas
    raw_hits.extend(_query_domain(
        f"Customer behavior age {age_group} purchase frequency persona",
        where={"domain": "customer"},
        n_results=2,
    ))

    # 4. Macro Economy (State + India)
    raw_hits.extend(_query_domain(
        f"India macro industrial indicator ASI NCF {location}",
        where={"domain": "macro"},
        n_results=2,
    ))

    # 5. Trend Seasonality (when fashion/apparel)
    if is_fashion:
        raw_hits.extend(_query_domain(
            "fashion monthly demand seasonality Holt-Winters forecast",
            where={"domain": "trend"},
            n_results=1,
        ))

    # 6. Curated India Founder Playbooks (Compliance, D2C/Platform, Unit Economics)
    raw_hits.extend(_query_domain(
        f"India launch compliance GST licensing {category} {platform} D2C unit economics",
        where={"domain": "playbook"},
        n_results=4,
    ))

    return _assign_citations(raw_hits)


def retrieve_for_followup(
    question: str,
    *,
    category: str = "",
    location: str = "",
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Retrieve top-k relevant chunks for a follow-up chat question."""
    is_beauty = _is_beauty_category(category, question)
    query = f"{question} {category} {location}".strip()

    if is_beauty:
        hits = _query_domain(query, n_results=top_k)
    else:
        # Exclude beauty competitor catalog when business is non-beauty
        hits = _query_domain(
            query,
            where={"domain": {"$ne": "competitor"}},
            n_results=top_k,
        )
    return _assign_citations(hits)


def format_citations_for_prompt(citations: list[dict[str, Any]]) -> str:
    """Format retrieved chunks as [S1], [S2], ... context block for LLM prompt."""
    lines = []
    for c in citations:
        lines.append(
            f"[{c['citation_id']}] ({c['scope_badge']} | {c['source_file']}) {c['text']}"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print("=== TEST A: Skincare in Delhi (Women 18-25, Instagram) ===")
    c_a = retrieve_for_launch_plan(
        idea="Minimalist skincare serum brand for women",
        category="Skincare",
        location="Delhi",
        age_group="18-25",
        platform="Instagram",
    )
    print(f"Retrieved {len(c_a)} unique cited chunks:")
    for c in c_a:
        print(f"  [{c['citation_id']}] domain={c['domain']} | scope={c['scope_badge']} | sim={c['similarity_score']} | {c['text'][:95]}...")

    print("\n=== TEST B: Cloud Kitchen in Mumbai (26-35, Zomato/Swiggy) ===")
    c_b = retrieve_for_launch_plan(
        idea="Healthy high-protein cloud kitchen",
        category="Cloud Kitchen",
        location="Mumbai",
        age_group="26-35",
        platform="Zomato/Swiggy",
    )
    competitor_leaks = [c for c in c_b if c["domain"] == "competitor"]
    print(f"Retrieved {len(c_b)} unique cited chunks | Skincare competitor leaks: {len(competitor_leaks)}")
    for c in c_b[:6]:
        print(f"  [{c['citation_id']}] domain={c['domain']} | scope={c['scope_badge']} | sim={c['similarity_score']} | {c['text'][:95]}...")

    print("\n=== TEST C: Follow-up Question ===")
    c_f = retrieve_for_followup("Do I need a cosmetic license if I use an OEM manufacturer?", category="Skincare", location="Delhi", top_k=3)
    for c in c_f:
        print(f"  [{c['citation_id']}] source={c['source_file']} | sim={c['similarity_score']} | {c['text'][:95]}...")
