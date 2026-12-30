"""Stage 9: FastAPI Backend Server for BizPilot AI.

Exposes REST and Server-Sent Events (SSE) endpoints connecting:
- Market Analytics Engine (src/analytics.py)
- Tuned ML Models & Forecasts (models/)
- Deterministic Financial Engine (src/finance.py)
- RAG Citation Retrieval (src/rag_query.py)
- SQLite Persistence (src/db.py)
- Gemini + Ollama Strategy Agent (src/llm_agent.py)
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

import httpx
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from api.schemas import (
    ChatRequest,
    FinanceSimulateRequest,
    LaunchRequest,
    PricePredictRequest,
    ProjectRenameRequest,
    RoadmapToggleRequest,
)
from src import db
from src.analytics import run_market_analysis
from src.config import (
    CHROMA_DIR,
    DB_PATH,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    MODELS_DIR,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    PROCESSED_DATA_DIR,
)
from src.finance import simulate_financials
from src.llm_agent import generate_launch_strategy, stream_followup_chat
from src.rag_query import retrieve_for_followup, retrieve_for_launch_plan
from src.what_if import run_what_if_scenario

app = FastAPI(
    title="BizPilot AI API",
    version="1.0.0",
    description="Data-backed AI Business Launch Assistant API",
)

_raw_origins = os.getenv("ALLOWED_ORIGINS", "*").strip()
_allow_origins = (
    ["*"]
    if _raw_origins == "*"
    else [o.strip() for o in _raw_origins.split(",") if o.strip()]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_db_path() -> Path:
    return DB_PATH


def _sse_event(event: str, data: Any) -> str:
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False)
    return f"event: {event}\ndata: {payload}\n\n"


@app.on_event("startup")
def _startup() -> None:
    db.init_db(_get_db_path())


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    db_path = _get_db_path()
    db.init_db(db_path)

    gemini_configured = bool(GEMINI_API_KEY) and GEMINI_API_KEY != "your_gemini_api_key_here"
    ollama_reachable = False
    try:
        with httpx.Client(timeout=1.5) as client:
            r = client.get(f"{OLLAMA_BASE_URL}/api/tags")
            ollama_reachable = r.status_code == 200
    except Exception:
        ollama_reachable = False

    return {
        "status": "ok",
        "database_ready": db_path.exists(),
        "chroma_ready": CHROMA_DIR.exists(),
        "ml_models_ready": (MODELS_DIR / "model_metrics.json").exists(),
        "llm": {
            "gemini_configured": gemini_configured,
            "gemini_model": GEMINI_MODEL,
            "ollama_reachable": ollama_reachable,
            "ollama_model": OLLAMA_MODEL,
        },
    }


@app.get("/api/projects")
def get_projects() -> dict[str, Any]:
    return {"projects": db.list_projects(db_path=_get_db_path())}


@app.get("/api/projects/{project_id}")
def get_project(project_id: str) -> dict[str, Any]:
    detail = db.get_project_detail(project_id, db_path=_get_db_path())
    if detail is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return detail


@app.patch("/api/projects/{project_id}")
def rename_project(project_id: str, req: ProjectRenameRequest) -> dict[str, Any]:
    ok = db.rename_project(project_id, req.title, db_path=_get_db_path())
    if not ok:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"ok": True, "id": project_id, "title": req.title.strip()}


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str) -> dict[str, Any]:
    ok = db.delete_project(project_id, db_path=_get_db_path())
    if not ok:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"ok": True, "id": project_id}


@app.patch("/api/roadmap/{task_id}")
def toggle_roadmap_task(task_id: str, req: RoadmapToggleRequest) -> dict[str, Any]:
    updated = db.toggle_roadmap_task(task_id, req.completed, db_path=_get_db_path())
    if updated is None:
        raise HTTPException(status_code=404, detail="Roadmap task not found.")
    return {"task": updated}


@app.post("/api/finance/simulate")
def finance_simulate(req: FinanceSimulateRequest) -> dict[str, Any]:
    try:
        return simulate_financials(**req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/models/metrics")
def get_model_metrics() -> dict[str, Any]:
    metrics_path = MODELS_DIR / "model_metrics.json"
    forecast_path = MODELS_DIR / "fashion_forecast.json"
    pincodes_path = PROCESSED_DATA_DIR / "delhi_pincode_clusters.csv"

    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else {}
    forecasts = json.loads(forecast_path.read_text(encoding="utf-8")) if forecast_path.exists() else {}
    pincode_clusters = (
        pd.read_csv(pincodes_path, dtype={"pincode": str}).to_dict(orient="records")
        if pincodes_path.exists()
        else []
    )
    return {
        "metrics": metrics,
        "forecasts": forecasts,
        "pincode_clusters": pincode_clusters,
    }


@lru_cache(maxsize=1)
def _load_price_model() -> dict[str, Any]:
    return joblib.load(MODELS_DIR / "cosmetics_price_model.joblib")


@app.post("/api/models/predict-price")
def predict_cosmetic_price(req: PricePredictRequest) -> dict[str, Any]:
    model_path = MODELS_DIR / "cosmetics_price_model.joblib"
    if not model_path.exists():
        raise HTTPException(status_code=404, detail="Price prediction model not found.")

    bundle = _load_price_model()
    top_forms = set(bundle.get("top_forms", []))
    top_types = set(bundle.get("top_types", []))

    form_clean = req.form if req.form in top_forms else "Other"
    type_clean = req.product_type if req.product_type in top_types else "Other"

    row = pd.DataFrame([{
        "category": req.category.strip().lower(),
        "subcategory": req.subcategory.strip().lower(),
        "website": req.website.strip(),
        "form_clean": form_clean,
        "type_clean": type_clean,
        "rating": float(req.rating),
        "log_reviews": float(np.log1p(req.review_count)),
        "has_ingredients_num": 1 if req.has_ingredients else 0,
    }])
    pred_log = float(bundle["model"].predict(row)[0])
    pred_inr = round(float(np.expm1(np.clip(pred_log, 0, 12))), 2)
    low_inr = round(pred_inr * 0.67, 2)
    high_inr = round(pred_inr * 1.33, 2)

    return {
        "predicted_price_inr": pred_inr,
        "typical_band_inr": [low_inr, high_inr],
        "model_winner": bundle.get("winner", "RandomForest"),
        "data_scope": "india_verified",
        "note": "Trained on 6,841 India beauty listings (Test R² log=0.6742, Median APE=33.4%).",
    }


@app.get("/api/data/quality")
def get_data_quality() -> dict[str, Any]:
    q_path = PROCESSED_DATA_DIR / "data_quality_report.json"
    if not q_path.exists():
        raise HTTPException(status_code=404, detail="Data quality report not found.")
    return json.loads(q_path.read_text(encoding="utf-8"))


@app.post("/api/launch/stream")
def launch_stream(req: LaunchRequest) -> StreamingResponse:
    """Run full BizPilot pipeline and stream progress events via SSE."""
    db_path = _get_db_path()
    auto_title = (req.title or f"{req.category} · {req.location}").strip()[:120]

    def _event_generator() -> Iterator[str]:
        try:
            yield _sse_event("step", {"step": "creating_project", "label": "Creating workspace & saving launch brief..."})
            project = db.create_project(
                title=auto_title,
                business_idea=req.idea,
                category=req.category,
                location=req.location,
                budget_inr=req.budget_inr,
                target_audience=req.age_group,
                gender=req.gender,
                platform=req.platform,
                db_path=db_path,
            )
            pid = project["id"]
            db.add_chat_message(
                project_id=pid,
                role="user",
                content=(
                    f"{req.idea}\n\n"
                    f"**Category:** {req.category} · **Location:** {req.location} · "
                    f"**Budget:** ₹{req.budget_inr:,.0f} · **Audience:** {req.age_group} ({req.gender}) · "
                    f"**Platform:** {req.platform}"
                ),
                db_path=db_path,
            )

            yield _sse_event("step", {"step": "analyzing_market", "label": "Analyzing Delhi enterprises, Indian competitors & macro data..."})
            analytics = run_market_analysis(
                idea=req.idea,
                category=req.category,
                location=req.location,
                age_group=req.age_group,
                gender=req.gender,
                platform=req.platform,
                budget_inr=req.budget_inr,
            )

            yield _sse_event("step", {"step": "running_finance", "label": "Computing ex-GST unit economics, break-even & 12-month cashflow..."})
            comp = analytics["modules"]["competitors"]
            benchmark_price = comp.get("price_summary", {}).get("median") if comp.get("matched") else None
            finance = simulate_financials(
                category=req.category,
                platform=req.platform,
                budget_inr=req.budget_inr,
                idea=req.idea,
                business_model=req.business_model,
                benchmark_price_inr=benchmark_price if req.selling_price_inr is None else None,
                selling_price_inr=req.selling_price_inr,
                gst_rate_pct=req.gst_rate_pct,
                price_includes_gst=req.price_includes_gst,
                gst_registered=req.gst_registered,
            )

            yield _sse_event("step", {"step": "retrieving_rag", "label": "Retrieving verified sources & India launch playbooks from ChromaDB..."})
            citations = retrieve_for_launch_plan(
                idea=req.idea,
                category=req.category,
                location=req.location,
                age_group=req.age_group,
                platform=req.platform,
            )

            yield _sse_event("step", {"step": "generating_strategy", "label": "Synthesizing grounded 7-module launch strategy & 90-day roadmap..."})
            strategy, provider_used = generate_launch_strategy(
                inputs=analytics["inputs"],
                analytics=analytics,
                finance=finance,
                citations=citations,
            )

            db.save_report(
                project_id=pid,
                analytics=analytics,
                finance=finance,
                strategy=strategy,
                citations=citations,
                provider_used=provider_used,
                db_path=db_path,
            )

            assistant_intro = (
                f"{strategy['executive_summary']}\n\n"
                f"**Top Next Actions:**\n"
                + "\n".join(f"- {item}" for item in strategy.get("risks_and_next_actions", [])[:3])
            )
            db.add_chat_message(
                project_id=pid,
                role="assistant",
                content=assistant_intro,
                citations=citations,
                db_path=db_path,
            )

            detail = db.get_project_detail(pid, db_path=db_path)
            yield _sse_event("complete", {"project_id": pid, "provider_used": provider_used, "detail": detail})
        except ValueError as exc:
            yield _sse_event("error", {"detail": str(exc)})
        except Exception as exc:
            yield _sse_event("error", {"detail": f"Launch pipeline error: {exc}"})

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/projects/{project_id}/chat/stream")
def chat_stream(project_id: str, req: ChatRequest) -> StreamingResponse:
    """Stream grounded follow-up Q&A for an existing project via SSE."""
    db_path = _get_db_path()
    detail = db.get_project_detail(project_id, db_path=db_path)
    if detail is None or detail.get("report") is None:
        raise HTTPException(status_code=404, detail="Project or report not found.")

    project = detail["project"]
    report = detail["report"]
    history = detail["chat_messages"]

    db.add_chat_message(project_id=project_id, role="user", content=req.question, db_path=db_path)

    # Detect & deterministically recompute What-If scenarios (budget, category, price, etc.)
    what_if = run_what_if_scenario(
        question=req.question,
        project=project,
        original_analytics=report["analytics"],
        original_finance=report["finance"],
    )
    eff_cat = what_if["updated_inputs"]["category"] if what_if else project["category"]
    eff_loc = what_if["updated_inputs"]["location"] if what_if else project["location"]

    citations = retrieve_for_followup(
        req.question,
        category=eff_cat,
        location=eff_loc,
        top_k=5,
    )

    def _event_generator() -> Iterator[str]:
        if what_if:
            yield _sse_event("what_if", what_if)
        yield _sse_event("citations", {"citations": citations})
        full_text: list[str] = []
        provider_used = ""
        try:
            for ev in stream_followup_chat(
                question=req.question,
                project=project,
                analytics=report["analytics"],
                finance=report["finance"],
                strategy=report["strategy"],
                citations=citations,
                history=history,
                what_if=what_if,
            ):
                if ev["type"] == "meta":
                    provider_used = ev["content"]
                    yield _sse_event("meta", {"provider": provider_used})
                elif ev["type"] == "token":
                    full_text.append(ev["content"])
                    yield _sse_event("token", {"text": ev["content"]})

            saved = db.add_chat_message(
                project_id=project_id,
                role="assistant",
                content="".join(full_text),
                citations=citations,
                db_path=db_path,
            )
            yield _sse_event("done", {"message": saved, "provider": provider_used})
        except Exception as exc:
            yield _sse_event("error", {"detail": f"Chat error: {exc}"})

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
