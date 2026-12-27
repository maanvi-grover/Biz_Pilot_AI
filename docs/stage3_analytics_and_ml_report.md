# BizPilot AI — Stage 3 Report: Market Analytics Engine & Tuned ML Models

**Status:** Completed & Verified  
**Code Modules:** `src/analytics.py`, `src/ml_models.py`  
**Artifacts Generated:** `models/customer_kmeans.joblib`, `models/pincode_kmeans.joblib`, `models/cosmetics_price_model.joblib`, `models/fashion_forecast.json`, `models/model_metrics.json`, `data/processed/delhi_pincode_clusters.csv`  
**Evaluation Notebook:** `notebooks/ml_models_evaluation.ipynb`

---

## 1. Architecture Philosophy: Exact Stats vs. ML vs. LLM

BizPilot AI deliberately assigns each task to the tool that solves it most reliably — instead of using an LLM for math or forcing ML where simple statistics are exact:

| Layer | Responsibility | Why This Choice |
|---|---|---|
| **Pandas Analytics (`src/analytics.py`)** | Exact counts, medians, quartiles, YoY growth, platform splits, coverage scoring | Deterministic, auditable, zero approximation error |
| **Classical ML (`src/ml_models.py`)** | Customer clustering, pincode hub clustering, expected price modeling, 12-month demand forecasting | Discovers latent patterns & future bands that simple counts cannot show; fast on CPU; evaluable with quantitative metrics |
| **RAG Embeddings (`all-MiniLM-L6-v2`)** | Semantic retrieval over summarized dataset chunks & playbooks *(Stage 5)* | Pretrained transformer works well out of the box — **no fine-tuning needed** |
| **LLM (Gemini + Ollama fallback)** | Narrative strategy, positioning, marketing & 90-day roadmap *(Stage 7)* | **RAG + Python tools** beats fine-tuning: stays updatable, cited (`[S1]`), and free of hallucinated numbers |

> **Tuning vs. Fine-Tuning:** For tabular `scikit-learn` models and `statsmodels` time-series models, we **train from scratch and tune hyperparameters** using quantitative validation (Silhouette Score, 5-fold Cross-Validation, and 12-month temporal backtesting). We do **not** fine-tune pretrained LLMs or embedding models.

---

## 2. Models Chosen, Hyperparameters Tuned & Real Results

### Model 1 — K-Means Customer Segmentation (`customer_kmeans.joblib`)
- **Dataset:** `data/processed/customer_behavior_clean.csv` (`3,900` rows, `data_scope = "global_us_proxy"`)
- **Why K-Means?** Simple, interpretable centroid-based clustering that turns raw buyer rows into clear founder-friendly personas with fast inference and low memory footprint.
- **Features Used:** `age`, `purchase_amount_usd`, `previous_purchases`, `review_rating`, `freq_days` *(numeric conversion of purchase frequency: Weekly=7, Bi-Weekly/Fortnightly=14, Monthly=30, Quarterly=90, Annually=365)*.
- **Preprocessing Pipeline:** `SimpleImputer(strategy="median")` → `StandardScaler()`.
- **Important Feature Exclusion (Data Audit Finding):** We **excluded** `used_discount`, `used_promo`, and `is_subscribed` because our audit discovered a **synthetic dataset artifact**: `0.0%` of Female rows had `discount_applied = Yes` vs. `63.2%` of Male rows. Including them would create artificial gender-split clusters instead of behavioral personas.
- **Hyperparameter Tuning Process:** Swept `n_clusters (k) ∈ [2, 3, 4, 5, 6, 7, 8]` with `init="k-means++"`, `n_init=20`, `max_iter=300`, `random_state=42`. Evaluated **Silhouette Score**, **Inertia (Elbow)**, **Calinski-Harabasz**, and **Davies-Bouldin**.
- **Selection Rule:** Highest Silhouette Score among actionable business persona counts `k ∈ [3..6]`.

| `k` | Inertia | Silhouette | Calinski-Harabasz | Davies-Bouldin |
|---:|---:|---:|---:|---:|
| 2 | 16,530.09 | 0.1557 | 700.35 | 2.2663 |
| **3 (Winner)** | **13,357.74** | **0.1948** | **896.00** | **1.7841** |
| 4 | 11,819.61 | 0.1820 | 843.88 | 1.6045 |
| 5 | 10,565.09 | 0.1926 | 823.50 | 1.4320 |
| 6 | 9,627.94 | 0.1916 | 798.55 | 1.3664 |
| 7 | 8,964.05 | 0.1947 | 762.61 | 1.3081 |
| 8 | 8,354.13 | 0.1977 | 741.82 | 1.2507 |

**Resulting Personas (`k = 3`):**
| Cluster | Persona Name | Size (%) | Avg Age | Avg Spend (USD) | Avg Prev Purchases | Avg Gap (Days) | Top Season |
|---:|---|---:|---:|---:|---:|---:|---|
| 0 | Mid-Age Frequent Shoppers | 1,646 (42.2%) | 42.1 | \$59.03 | 12.9 | 41.6 | Spring |
| 1 | Mid-Age Frequent Repeat Buyers | 1,682 (43.1%) | 45.8 | \$60.35 | 37.8 | 41.9 | Spring |
| 2 | Mid-Age Occasional Shoppers | 572 (14.7%) | 44.7 | \$60.17 | 24.6 | 365.0 | Fall |

> **Honest Limitation:** The modest Silhouette score (`0.1948`) reflects that this Kaggle dataset is fairly uniformly distributed across age and spend; the dominant real separation is purchase cadence (`~42 days` vs `365 days`) and loyalty (`12.9` vs `37.8` previous purchases).

---

### Model 2 — Delhi Pincode Opportunity Clustering (`pincode_kmeans.joblib`)
- **Dataset:** `data/processed/delhi_enterprises_clean.csv` (`data_scope = "central_delhi_only"`), aggregated by pincode and filtered to `total_businesses >= 10` (`86` active pincodes modeled to avoid noisy typos).
- **Why K-Means?** Allows founders comparing launch areas in Central Delhi to distinguish saturated hubs from fast-growing emerging pockets in one visual scatter chart.
- **Features Used:** `log1p(total_businesses)` *(compresses extreme hub skew)*, `recent_share_pct` *(percentage registered in 2024–2026)*, `sector_diversity` *(number of unique sector groups)*.
- **Hyperparameter Tuning Process:** Swept `n_clusters (k) ∈ [2, 3, 4, 5, 6]` with `init="k-means++"`, `n_init=20`, `max_iter=300`, `random_state=42`. Selection rule: highest Silhouette among `k ∈ [3..5]`.

| `k` | Inertia | Silhouette | Calinski-Harabasz | Davies-Bouldin |
|---:|---:|---:|---:|---:|
| 2 | 147.17 | 0.3595 | 63.26 | 1.0492 |
| 3 | 98.23 | 0.3816 | 67.50 | 0.9402 |
| **4 (Winner)** | **73.13** | **0.3824** | **69.09** | **0.8168** |
| 5 | 58.19 | 0.3422 | 69.53 | 0.9011 |
| 6 | 47.59 | 0.3666 | 70.74 | 0.8230 |

**Resulting Hub Types (`k = 4`, Silhouette = `0.3824`, Davies-Bouldin = `0.8168`):**
| Cluster Label | Pincodes | Avg Businesses | Avg Recent Share (`2024–2026`) | Avg Sector Diversity | Sample Pincodes |
|---|---:|---:|---:|---:|---|
| High-Density Growing Hub | 14 | 5,035.4 | 52.7% | 12.0 | `110006`, `110005`, `110055`, `110008`, `110002` |
| Saturated Established Hub | 38 | 79.1 | 39.4% | 10.8 | `110015`, `110035`, `110092`, `110028`, `110009` |
| Emerging Fast-Growth Pocket | 10 | 18.9 | 54.5% | 7.4 | `110043`, `110004`, `110010`, `110081`, `110013` |
| Low-Density Developing Zone | 24 | 21.0 | 30.4% | 7.2 | `110039`, `110040`, `110095`, `110063`, `110037` |

*(Full lookup table saved to `data/processed/delhi_pincode_clusters.csv` for React scatter visualizations.)*

---

### Model 3 — India Cosmetics Price Positioning Regressor (`cosmetics_price_model.joblib`)
- **Dataset:** `data/processed/cosmetics_clean.csv`, filtered strictly to `country == "India"` and `price_inr > 0` (`6,841` train / `1,711` held-out test, **80/20 split stratified by `category`**).
- **Target:** `log1p(price_inr)` (handles heavy right-skew in luxury products; predictions converted back to INR with `expm1`).
- **Features Used:**
  - *Categorical (`OneHotEncoder(handle_unknown="ignore")`):* `category`, `subcategory`, `website`, `form_clean` (top 20 + `"Other"`), `type_clean` (top 20 + `"Other"`).
  - *Numerical (`SimpleImputer(median)` → `StandardScaler`):* `rating`, `log_reviews` (`log1p(review_count)`), `has_ingredients_num`.
- **Why Compare 3 Models?**
  - **Ridge Regression** — fast regularized linear baseline.
  - **Random Forest Regressor** — captures non-linear interactions (e.g., *Sephora × serum × glass bottle*) robustly without sensitive feature scaling.
  - **Gradient Boosting Regressor** — sequential residual learner that often excels on tabular pricing data.
- **Exact Hyperparameters Tuned (5-fold CV optimizing `neg_mean_absolute_error` on log-price):**
  - `Ridge` (`GridSearchCV`): `alpha ∈ [0.1, 1.0, 5.0, 10.0, 25.0, 50.0]`
  - `RandomForest` (`RandomizedSearchCV`, `n_iter=18`): `n_estimators ∈ [150, 250, 350]`, `max_depth ∈ [12, 20, None]`, `min_samples_split ∈ [2, 5, 10]`, `min_samples_leaf ∈ [1, 2, 4]`, `max_features ∈ ["sqrt", 0.7]`
  - `GradientBoosting` (`RandomizedSearchCV`, `n_iter=18`): `n_estimators ∈ [120, 200, 300]`, `learning_rate ∈ [0.03, 0.05, 0.1]`, `max_depth ∈ [3, 4, 6]`, `subsample ∈ [0.8, 1.0]`, `min_samples_leaf ∈ [3, 8, 15]`

| Model | Best Hyperparameters | CV MAE (log) | Test MAE (log) | Test R² (log) | Test MAE (INR) | Test RMSE (INR) | Median APE |
|---|---|---:|---:|---:|---:|---:|---:|
| Ridge (Baseline) | `alpha=0.1` | 0.5650 | 0.5817 | 0.6060 | ₹1,025.03 | ₹2,201.63 | 41.3% |
| **RandomForest (Winner)** | `n_estimators=250, max_depth=20, min_samples_split=5, min_samples_leaf=2, max_features=0.7` | **0.4778** | **0.4928** | **0.6742** | **₹871.50** | ₹2,069.94 | **33.4%** |
| GradientBoosting | `n_estimators=300, learning_rate=0.05, max_depth=6, subsample=0.8, min_samples_leaf=3` | 0.4882 | 0.4976 | 0.6796 | ₹880.10 | ₹2,050.41 | 35.2% |

- **Business Output:** Found **`249` value-gap products** (`rating >= 4.3`, `review_count >= 20`, priced `>= 25%` below model-expected price).
- **Honest Limitation Discovered:** Some top value-gap items are travel/mini sizes (e.g., *17 ml pocket perfumes* priced at ₹69 vs. expected ₹540) because raw `size` strings are not yet parsed into standardized numeric `ml`/`g`. Parsing numeric pack size (`price_per_ml`) is a clear **future accuracy upgrade** that will cut Median APE even further.

---

### Model 4 — Fashion Trend 12-Month Demand Forecasting (`fashion_forecast.json`)
- **Dataset:** `data/processed/fashion_trends_clean.csv` (`61` monthly observations, `2021-11` → `2026-11`).
- **Why Holt-Winters Exponential Smoothing?** Ideal for short monthly seasonal series (`~5` years) where deep learning or heavy ARIMA overfits, while capturing trend, damping, and 12-month seasonality cleanly.
- **Validation Strategy (Strict Temporal Backtest):** Train on first `49` months (`2021-11` → `2025-11`), evaluate on held-out **last `12` months** (`2025-12` → `2026-11`). After picking the winner with lowest backtest **MAE**, refit on all `61` months to forecast **`2026-12` → `2027-11`** with an ~80% interval (`± 1.28 × backtest RMSE`, clipped to `[0, 100]`).
- **Models Compared:** `SeasonalNaive` baseline vs. `ExponentialSmoothing(seasonal_periods=12)` across `seasonal ∈ ["add", "mul"]` and `damped_trend ∈ [False, True]`.

#### `trend_series_1` Results
| Model | Backtest MAE | Backtest RMSE | Backtest MAPE |
|---|---:|---:|---:|
| SeasonalNaive (Baseline) | 5.17 | 6.04 | 9.4% |
| HW_Add_NoDamp | 5.81 | 8.29 | 13.8% |
| HW_Add_Damped | 6.65 | 8.98 | 15.2% |
| HW_Mul_NoDamp | 4.37 | 5.58 | 9.2% |
| **HW_Mul_Damped (Winner)** | **4.13** | **5.27** | **8.8%** |

#### `trend_series_2` Results
| Model | Backtest MAE | Backtest RMSE | Backtest MAPE |
|---|---:|---:|---:|
| SeasonalNaive (Baseline) | 12.08 | 19.74 | 17.5% |
| **HW_Add_NoDamp (Winner)** | **11.40** | **19.74** | **15.6%** |
| HW_Add_Damped | 13.18 | 17.36 | 21.2% |
| HW_Mul_NoDamp | 11.67 | 16.79 | 18.1% |
| HW_Mul_Damped | 11.60 | 16.82 | 17.9% |

---

## 3. What Our Two Analytics Test Cases Check (Test A & Test B)

In `src/analytics.py`, `run_market_analysis(...)` runs all 5 deterministic Pandas modules end-to-end and assigns an honest **`data_coverage_score` (0–100)**. We designed two contrasting test cases to verify both **strong matching** and **honest refusal**:

### Test A — High-Coverage Case (*Happy Path*)
- **Inputs:** `idea="Launch a minimalist skincare brand for young women via Instagram"`, `category="Skincare"`, `location="Delhi"`, `age_group="18-25"`, `gender="Female"`, `platform="Instagram"`, `budget_inr=200000`
- **What it tests:**
  1. Delhi enterprise matcher maps `"skincare"` → `Beauty & Personal Care` with **word-boundary regex** (avoiding false positives!).
  2. Cosmetics matcher filters strictly to `country == "India"` and `category == "skincare"`, returning verified INR pricing quartiles, top brands, platforms, and scatter points.
  3. Customer filter narrows cleanly to `Female` + `18-25` and surfaces the dataset artifact warning.
  4. Macro ASI resolves `"Delhi"` state and returns `NCF`/`NFA` series in INR Crore.
- **Verified Output:**
  - `data_coverage_score`: **`100 / 100`**
  - Central Delhi `Beauty & Personal Care` matches: **`1,872` businesses** *(down from 2,101 after catching & fixing substring bug!)*
  - India Skincare competitors matched: **`True`** (`970` products, median price **₹1,150.00**)
  - Customer segment: **`173` rows** (explicitly flagged with global-proxy + gender-discount artifact warning)

### Test B — Partial-Coverage Case (*Honest Refusal Test*)
- **Inputs:** `idea="Launch a healthy cloud kitchen delivering high-protein meal bowls"`, `category="Cloud Kitchen"`, `location="Mumbai"`, `age_group="26-35"`, `gender="All"`, `platform="Zomato/Swiggy"`, `budget_inr=300000`
- **What it tests:**
  1. Ensures BizPilot AI **does NOT force skincare competitors** onto a food business (`matched: False` with a clear explanation).
  2. Ensures Mumbai is **NOT mislabeled** as Central Delhi (`is_exact_location_match: False` + benchmark warning).
  3. Ensures Macro ASI dynamically switches from `Delhi` → **`Maharashtra`** (`latest NCF YoY: +60.8%`).
  4. Ensures `data_coverage_score` drops honestly (`50 / 100`, not fake `100`).
- **Verified Output:**
  - `data_coverage_score`: **`50 / 100`**
  - Delhi exact location match: **`False`** (shows `5,086` Central Delhi `Food & Hospitality` businesses strictly as an urban benchmark)
  - Competitors matched: **`False`** *(explains catalog currently covers beauty/personal care)*
  - Macro ASI state: **`Maharashtra`** (`latest NCF YoY: 60.8%`)

---

## 4. Real Bugs & Data Artifacts Caught During Stage 3

1. **Substring Regex False Positives (`src/analytics.py`):** Initial keyword search matched `"spa"` inside `"newspapers"` (`115` rows) and `"hair"` inside `"hairnets"` (`77` rows). Switching to word-boundary regex (`\b`) removed **229 false-positive Beauty rows** (`2,101 → 1,872`) and **118 false-positive Food rows** (`5,204 → 5,086`).
2. **Synthetic Gender-Discount Artifact (`customer_behavior_clean.csv`):** All `Female` rows show `0.0%` Discount Applied while `Male` rows show `63.2%`. Caught during Test A, excluded from K-Means features, and surfaced as an explicit warning in the analytics JSON.
3. **Unparsed Pack Sizes in Value-Gap Ranking (`cosmetics_clean.csv`):** Mini/pocket items (e.g., 17 ml) appear cheaper than expected because numeric volume isn't parsed yet. Logged as a future feature upgrade (`price_per_ml`).

---

## 5. Next Stage Preview
With Stage 3 complete, **Stage 4** will build the **Deterministic Financial Planner (`src/finance.py`)** — 100% Python unit economics, startup budget allocation, 12-month cashflow, break-even calculations, and live scenario simulation for interactive React sliders.
