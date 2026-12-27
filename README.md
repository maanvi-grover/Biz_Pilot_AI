# BizPilot AI — Data-Backed Business Launch Assistant

**BizPilot AI** helps aspiring Indian entrepreneurs and first-time founders turn a raw business idea into a **data-backed, actionable 90-day launch strategy** — combining real Indian datasets, tuned classical ML models, deterministic Python financial math (`Decimal` precision), ChromaDB RAG citations, and a minimalist Claude-inspired React dashboard.

---

## Key Differentiators (vs. a Generic ChatGPT Wrapper)
- **Real Dataset Intelligence:** Analyzes 74,501 Central Delhi enterprise registrations, 12,555 cosmetic e-commerce listings (8,868 India verified), 3,900 customer behavior records, ASI macro indicators (`2000–2024`), and 61 months of fashion demand trends.
- **Tuned Classical ML (`models/`):**
  - Customer Segmentation (`K-Means, k=3`, Silhouette `0.1948`)
  - Central Delhi Pincode Opportunity Clustering (`K-Means, k=4`, Silhouette `0.3824`)
  - India Cosmetics Price Positioning (`RandomForest`, Test `R²(log)=0.6742`, MAE `₹871.50`)
  - 12-Month Fashion Demand Forecasts (`Holt-Winters` backtested over 12-month holdout, `8.8%` MAPE on series 1)
- **100% Deterministic Financial Engine (`src/finance.py`):** Ex-GST revenue separation, GST Input Tax Credit estimation, blended new/repeat CAC, startup budget classification (`actual_capex` vs. `initial_launch_expenditure`), working capital & cash conversion cycle, profit-vs-cashflow separation, and live interactive sliders.
- **Direct RAG Pipeline (`src/rag_build.py` + `src/rag_query.py`):** `sentence-transformers` (`all-MiniLM-L6-v2`) + `ChromaDB` (`140` metadata-tagged chunks) with strict domain filtering and clickable `[S1]`, `[S2]` citations.
- **What-If Scenario Re-Runner (`src/what_if.py`):** Follow-up chat questions like *"What if I increase my budget to ₹5 lakh?"* or *"What if I change from skincare to makeup?"* deterministically re-run Python analytics & finance before the LLM responds.

---

## Project Structure
```text
BizPilot - AI/
├── api/                 # FastAPI server + SSE streaming endpoints
├── data/
│   ├── raw/             # Original datasets (untouched)
│   ├── processed/       # Cleaned CSVs, executed preprocessing notebooks & rag_documents.jsonl
│   └── playbooks/       # Curated India compliance, D2C & unit economics guides
├── docs/                # Stage 3, 4 & 5 technical reports (.docx & .md)
├── frontend/            # React + Vite + TypeScript + Tailwind minimalist dashboard
├── models/              # Saved scikit-learn .joblib models, forecasts & metrics
├── notebooks/           # Live ML training/tuning & evaluation notebooks
├── src/                 # Core Python analytics, ML, finance, RAG, SQLite & LLM modules
└── tests/               # Automated unit & API integration tests (22 passing)
```

---

## Quick Start

### 1. Configure `.env`
Copy `.env.example` to `.env` and add your free Google Gemini key (and/or install local [Ollama](https://ollama.com) with `ollama pull qwen2.5:7b`):
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

### 2. Start the FastAPI Backend (`http://localhost:8000`)
```powershell
.\venv\Scripts\python.exe -m uvicorn api.main:app --reload --port 8000
```

### 3. Start the React Frontend (`http://localhost:5173`)
In a second terminal:
```powershell
cd frontend
npm run dev
```
Open **http://localhost:5173** in your browser.

---

## Running Tests
```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```
