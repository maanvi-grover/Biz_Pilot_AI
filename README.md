# BizPilot AI — Data-Backed Business Launch Intelligence

**BizPilot AI** turns a raw Indian startup idea into a **data-backed, actionable 90-day launch strategy** — combining real Indian datasets, tuned classical ML models, deterministic `Decimal` financial math, local ChromaDB RAG citations, What-If scenario re-simulation, and a minimalist Claude-inspired React dashboard.

> **Live Demo:** `https://biz-pilot-ai-beta.vercel.app/` · **Backend API:** Hosted on Render (Docker)

---

## System Architecture

```mermaid
flowchart LR
    UI["React + Vite + Tailwind UI<br/>(Split Chat + Artifact Dashboard)"] <-->|"REST + SSE Streaming"| API["FastAPI Server<br/>(api/main.py)"]

    API --> ANA["Pandas Analytics<br/>(src/analytics.py)"]
    API --> ML["Tuned ML Models<br/>(models/*.joblib & .json)"]
    API --> FIN["Deterministic Finance<br/>(src/finance.py · Decimal)"]
    API --> WIF["What-If Re-Runner<br/>(src/what_if.py)"]
    API --> RAG["ChromaDB + all-MiniLM-L6-v2<br/>(144 metadata-tagged chunks)"]
    API --> DB["SQLite Persistence<br/>(data/bizpilot.db)"]

    ANA & FIN & RAG --> LLM["Grounded AI Agent<br/>(Gemini 2.5 Flash → Ollama fallback)"]
    LLM --> UI
```

---

## Verified ML & RAG Benchmarks

| Component | Model / Method | Dataset & Split | Verified Result |
|---|---|---|---|
| **India Cosmetics Price Positioning** | `RandomForestRegressor` (5-fold CV) | `8,552` India rows (`6,841` train / `1,711` test) | **Test `R²(log) = 0.6742`**, MAE `₹871.50`, Median APE `33.4%` |
| **Delhi Pincode Opportunity Hubs** | `K-Means` (`k=4`, `k-means++`) | `86` active Central Delhi pincodes (`74,501` rows) | **Silhouette `0.3824`**, Davies-Bouldin `0.8168` |
| **Demand Seasonality Forecast** | `Holt-Winters` (12-mo backtest) | `61` monthly rows (`49` train / `12` test) | **MAE `4.13`, MAPE `8.8%`** (`trend_series_1`) |
| **Customer Behavior Personas** | `K-Means` (`k=3`, `k-means++`) | `3,900` shopper rows (Global/US proxy) | Silhouette `0.1948` *(modest spread noted honestly)* |
| **RAG Retrieval Quality** | `ChromaDB` + `ONNXMiniLM_L6_V2` | `144` chunks across 6 domains, `12`-query eval | **`Hit@5 = 100.0%`**, **`MRR@5 = 1.0`**, **`Leakage = 0.0%`** |
| **Automated Test Suite** | `unittest` (Finance, DB, Agent, API, What-If, RAG) | `tests/` | **`24 / 24` tests passing** |

---

## Key Differentiators (vs. a Generic ChatGPT Wrapper)
- **Deterministic Python Financials (`src/finance.py`):** Ex-GST revenue separation, GST Input Tax Credit tracking, blended new/repeat CAC, CapEx vs. initial launch expenditure, working capital & cash conversion cycle, profit-vs-cashflow separation, and live sliders.
- **Universal Business Model Archetypes:** Automatically routes any niche (`physical_d2c`, `service_agency`, `food_hospitality`, `saas_digital`, `local_service`) — e.g., an *Influencer Ad Agency* runs with `₹0` inventory/shipping and client-retainer economics.
- **What-If Chat Re-Runner (`src/what_if.py`):** Asking *"What if I increase my budget to ₹5 lakh?"* or *"What if I switch from skincare to makeup?"* deterministically recomputes Python metrics before the LLM responds.
- **Strict Scope Transparency:** Clearly tags `India Verified`, `Central Delhi Only`, `Global Proxy (US USD)`, `Curated India Playbook`, and `Requires Professional Verification`.

---

## Quick Start (Local Windows)

### 1. Configure `.env`
Copy `.env.example` to `.env` and add your free Google Gemini key (and/or install local [Ollama](https://ollama.com) with `ollama pull qwen2.5:7b`):
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### 2. Launch Everything in One Command
```powershell
.\start_dev.ps1
```
*(Starts FastAPI on `http://localhost:8000`, Vite React on `http://localhost:5173`, and opens your browser.)*

### 3. Run All Tests
```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Cloud Deployment (Render + Vercel)
- **Backend (Render · Docker):** Uses [Dockerfile](Dockerfile) + [requirements.deploy.txt](requirements.deploy.txt) (lightweight ONNX MiniLM, zero PyTorch, fits inside Render's 512 MiB free tier). Set `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-2.5-flash`, and `ALLOWED_ORIGINS`.
- **Frontend (Vercel · Vite):** Root Directory `frontend` with `VITE_API_URL` pointing to the Render service URL.

---

## Project Structure
```text
BizPilot - AI/
├── api/                 # FastAPI server + SSE streaming endpoints
├── data/
│   ├── raw/             # Original datasets (untouched)
│   ├── processed/       # Cleaned CSVs, executed notebooks & rag_documents.jsonl
│   └── playbooks/       # Curated India compliance, D2C, agency & finance guides
├── docs/                # Stage 3, 4 & 5 technical reports (.docx & .md)
├── frontend/            # React + Vite + TypeScript + Tailwind minimalist dashboard
├── models/              # Saved .joblib models, forecasts, ML & RAG eval metrics
├── notebooks/           # Live ML training/tuning & evaluation notebooks
├── src/                 # Analytics, ML, Finance, RAG, What-If, SQLite & LLM modules
├── tests/               # Automated unit & integration tests (24 tests)
└── start_dev.ps1        # One-command local launcher
```
