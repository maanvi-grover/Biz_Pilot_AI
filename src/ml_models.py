"""Stage 3b: Tuned Machine Learning & Forecasting Models for BizPilot AI.

Trains, tunes, backtests, and evaluates 4 genuinely useful models:
1. Customer Segmentation (K-Means) on customer_behavior_clean.csv
2. Delhi Pincode Opportunity Clustering (K-Means) on delhi_enterprises_clean.csv
3. India Cosmetics Price Positioning (Ridge vs RF vs GBR) on cosmetics_clean.csv
4. Fashion Trend 12-Month Forecast (Seasonal Naive vs Holt-Winters) on fashion_trends_clean.csv

Saves trained model artifacts into models/, cluster lookup into data/processed/,
and full tuning logs + metrics into models/model_metrics.json.
"""

from __future__ import annotations

import json
import warnings
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    silhouette_score,
)
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from src.config import MODELS_DIR, PROCESSED_DATA_DIR

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)

RANDOM_STATE = 42


def _freq_to_days(val: Any) -> float:
    mapping = {
        "weekly": 7.0,
        "bi-weekly": 14.0,
        "fortnightly": 14.0,
        "monthly": 30.0,
        "every 3 months": 90.0,
        "quarterly": 90.0,
        "annually": 365.0,
    }
    return mapping.get(str(val or "").strip().lower(), 30.0)


# ---------------------------------------------------------------------------
# Model 1: Customer Segmentation (K-Means + Silhouette Tuning)
# ---------------------------------------------------------------------------
def train_customer_segmentation() -> dict[str, Any]:
    df = pd.read_csv(PROCESSED_DATA_DIR / "customer_behavior_clean.csv")
    df["freq_days"] = df["frequency_of_purchases"].apply(_freq_to_days)

    # Deliberately EXCLUDE used_discount / used_promo / is_subscribed because
    # those binary flags have a synthetic 0% Female vs 63.2% Male artifact.
    features = ["age", "purchase_amount_usd", "previous_purchases", "review_rating", "freq_days"]
    X_raw = df[features].copy()

    pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    X_scaled = pipe.fit_transform(X_raw)

    tuning_log = []
    best_k = 4
    best_sil_actionable = -1.0
    models_by_k = {}
    for k in range(2, 9):
        km = KMeans(n_clusters=k, init="k-means++", n_init=20, max_iter=300, random_state=RANDOM_STATE)
        labels = km.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels))
        ch = float(calinski_harabasz_score(X_scaled, labels))
        db = float(davies_bouldin_score(X_scaled, labels))
        tuning_log.append({
            "k": k,
            "inertia": round(float(km.inertia_), 2),
            "silhouette": round(sil, 4),
            "calinski_harabasz": round(ch, 2),
            "davies_bouldin": round(db, 4),
        })
        models_by_k[k] = (km, labels, sil)
        if 3 <= k <= 6 and sil > best_sil_actionable:
            best_sil_actionable = sil
            best_k = k

    winner_km, winner_labels, winner_sil = models_by_k[best_k]
    df["cluster_id"] = winner_labels

    # Build human-readable persona profiles from cluster means
    overall_age = df["age"].mean()
    overall_spend = df["purchase_amount_usd"].mean()
    overall_prev = df["previous_purchases"].mean()
    overall_freq = df["freq_days"].mean()

    profiles = []
    for cid in range(best_k):
        sub = df[df["cluster_id"] == cid]
        age_m = float(sub["age"].mean())
        spend_m = float(sub["purchase_amount_usd"].mean())
        prev_m = float(sub["previous_purchases"].mean())
        freq_m = float(sub["freq_days"].mean())
        rating_m = float(sub["review_rating"].mean())

        # Descriptive persona label based on dominant relative trait
        traits = []
        traits.append("Younger" if age_m < overall_age - 3 else ("Older" if age_m > overall_age + 3 else "Mid-Age"))
        if spend_m > overall_spend + 5:
            traits.append("High-Spend")
        elif spend_m < overall_spend - 5:
            traits.append("Value-Focused")
        if freq_m < overall_freq - 15:
            traits.append("Frequent")
        elif freq_m > overall_freq + 30:
            traits.append("Occasional")
        if prev_m > overall_prev + 4:
            traits.append("Repeat Buyers")
        else:
            traits.append("Shoppers")

        profiles.append({
            "cluster_id": int(cid),
            "persona_name": " ".join(traits),
            "size": int(len(sub)),
            "share_pct": round(float(len(sub) / len(df) * 100), 1),
            "avg_age": round(age_m, 1),
            "avg_spend_usd": round(spend_m, 2),
            "avg_previous_purchases": round(prev_m, 1),
            "avg_review_rating": round(rating_m, 2),
            "avg_purchase_gap_days": round(freq_m, 1),
            "top_category": str(sub["category"].mode().iloc[0]),
            "top_season": str(sub["season"].mode().iloc[0]),
        })

    artifact = {
        "preprocessor": pipe,
        "model": winner_km,
        "features": features,
        "profiles": profiles,
    }
    joblib.dump(artifact, MODELS_DIR / "customer_kmeans.joblib")

    return {
        "model_name": "K-Means Customer Segmentation",
        "artifact": "models/customer_kmeans.joblib",
        "data_scope": "global_us_proxy",
        "features_used": features,
        "excluded_features_note": "Excluded used_discount, used_promo, and is_subscribed due to confirmed synthetic 0% Female vs 63.2% Male dataset artifact.",
        "hyperparameters_tuned": {"n_clusters (k)": list(range(2, 9)), "init": "k-means++", "n_init": 20, "max_iter": 300},
        "selection_rule": "Highest Silhouette score among actionable k in [3..6]",
        "best_k": int(best_k),
        "best_silhouette": round(winner_sil, 4),
        "tuning_log": tuning_log,
        "personas": profiles,
    }


# ---------------------------------------------------------------------------
# Model 2: Delhi Pincode Opportunity Clustering (K-Means)
# ---------------------------------------------------------------------------
def train_pincode_clustering() -> dict[str, Any]:
    df = pd.read_csv(
        PROCESSED_DATA_DIR / "delhi_enterprises_clean.csv",
        dtype={"pincode": str, "nic_code": str},
        low_memory=False,
    )
    valid = df[df["pincode"] != "UNKNOWN"].copy()
    valid["is_recent"] = valid["reg_year"].fillna(0) >= 2024

    agg = (
        valid.groupby("pincode")
        .agg(
            total_businesses=("enterprise_name", "count"),
            recent_businesses=("is_recent", "sum"),
            sector_diversity=("sector_group", "nunique"),
            beauty_count=("sector_group", lambda s: int((s == "Beauty & Personal Care").sum())),
            apparel_count=("sector_group", lambda s: int((s == "Apparel & Textiles").sum())),
            food_count=("sector_group", lambda s: int((s == "Food & Hospitality").sum())),
        )
        .reset_index()
    )
    # Filter stray pincodes with < 10 businesses to prevent outlier distortion
    agg = agg[agg["total_businesses"] >= 10].copy().reset_index(drop=True)
    agg["recent_share_pct"] = (agg["recent_businesses"] / agg["total_businesses"]) * 100.0
    agg["log_total_businesses"] = np.log1p(agg["total_businesses"])

    features = ["log_total_businesses", "recent_share_pct", "sector_diversity"]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(agg[features])

    tuning_log = []
    best_k = 4
    best_sil_actionable = -1.0
    models_by_k = {}
    for k in range(2, 7):
        km = KMeans(n_clusters=k, init="k-means++", n_init=20, max_iter=300, random_state=RANDOM_STATE)
        labels = km.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels))
        ch = float(calinski_harabasz_score(X_scaled, labels))
        db = float(davies_bouldin_score(X_scaled, labels))
        tuning_log.append({
            "k": k,
            "inertia": round(float(km.inertia_), 2),
            "silhouette": round(sil, 4),
            "calinski_harabasz": round(ch, 2),
            "davies_bouldin": round(db, 4),
        })
        models_by_k[k] = (km, labels, sil)
        if 3 <= k <= 5 and sil > best_sil_actionable:
            best_sil_actionable = sil
            best_k = k

    winner_km, winner_labels, winner_sil = models_by_k[best_k]
    agg["cluster_id"] = winner_labels

    # Label clusters relative to density & recent growth velocity
    med_total = float(agg["total_businesses"].median())
    med_growth = float(agg["recent_share_pct"].median())

    cluster_summaries = []
    label_map = {}
    for cid in range(best_k):
        sub = agg[agg["cluster_id"] == cid]
        t_mean = float(sub["total_businesses"].mean())
        g_mean = float(sub["recent_share_pct"].mean())
        d_mean = float(sub["sector_diversity"].mean())

        if t_mean >= med_total * 1.5 and g_mean >= med_growth:
            lbl = "High-Density Growing Hub"
        elif t_mean >= med_total * 1.5:
            lbl = "Saturated Established Hub"
        elif g_mean >= med_growth:
            lbl = "Emerging Fast-Growth Pocket"
        else:
            lbl = "Low-Density Developing Zone"

        # Ensure unique label suffix if two clusters fall in same quadrant
        if lbl in label_map.values():
            lbl = f"{lbl} ({cid + 1})"
        label_map[cid] = lbl

        cluster_summaries.append({
            "cluster_id": int(cid),
            "label": lbl,
            "pincode_count": int(len(sub)),
            "avg_total_businesses": round(t_mean, 1),
            "avg_recent_share_pct": round(g_mean, 1),
            "avg_sector_diversity": round(d_mean, 1),
            "sample_pincodes": sub.sort_values("total_businesses", ascending=False)["pincode"].head(5).tolist(),
        })

    agg["cluster_label"] = agg["cluster_id"].map(label_map)
    agg.to_csv(PROCESSED_DATA_DIR / "delhi_pincode_clusters.csv", index=False)

    joblib.dump(
        {"scaler": scaler, "model": winner_km, "features": features, "label_map": label_map},
        MODELS_DIR / "pincode_kmeans.joblib",
    )

    return {
        "model_name": "K-Means Delhi Pincode Opportunity Clustering",
        "artifact": "models/pincode_kmeans.joblib",
        "cluster_lookup_csv": "data/processed/delhi_pincode_clusters.csv",
        "data_scope": "central_delhi_only",
        "pincodes_modeled": int(len(agg)),
        "min_business_filter": 10,
        "features_used": features,
        "hyperparameters_tuned": {"n_clusters (k)": list(range(2, 7)), "init": "k-means++", "n_init": 20, "max_iter": 300},
        "selection_rule": "Highest Silhouette score among actionable k in [3..5]",
        "best_k": int(best_k),
        "best_silhouette": round(winner_sil, 4),
        "tuning_log": tuning_log,
        "clusters": cluster_summaries,
    }


# ---------------------------------------------------------------------------
# Model 3: India Cosmetics Price Positioning Model (Ridge vs RF vs GBR)
# ---------------------------------------------------------------------------
def train_cosmetics_price_model() -> dict[str, Any]:
    df = pd.read_csv(PROCESSED_DATA_DIR / "cosmetics_clean.csv", low_memory=False)
    ind = df[(df["country"] == "India") & df["price_inr"].notna() & (df["price_inr"] > 0)].copy()

    # Keep top forms/types to keep encoding clean & compact
    top_forms = ind["form"].value_counts().head(20).index
    top_types = ind["type"].value_counts().head(20).index
    ind["form_clean"] = ind["form"].where(ind["form"].isin(top_forms), "Other")
    ind["type_clean"] = ind["type"].where(ind["type"].isin(top_types), "Other")
    ind["log_reviews"] = np.log1p(ind["review_count"].fillna(0).astype(float))
    ind["has_ingredients_num"] = ind["has_ingredients"].astype(int)

    cat_features = ["category", "subcategory", "website", "form_clean", "type_clean"]
    num_features = ["rating", "log_reviews", "has_ingredients_num"]

    X = ind[cat_features + num_features]
    y_inr = ind["price_inr"].astype(float).values
    y_log = np.log1p(y_inr)

    X_train, X_test, y_train_log, y_test_log, _, y_test_inr = train_test_split(
        X, y_log, y_inr, test_size=0.20, random_state=RANDOM_STATE, stratify=ind["category"]
    )

    preprocessor = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_features),
        ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num_features),
    ])

    candidates = [
        (
            "Ridge",
            Pipeline([("prep", preprocessor), ("reg", Ridge())]),
            {"reg__alpha": [0.1, 1.0, 5.0, 10.0, 25.0, 50.0]},
            "grid",
        ),
        (
            "RandomForest",
            Pipeline([("prep", preprocessor), ("reg", RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=-1))]),
            {
                "reg__n_estimators": [150, 250, 350],
                "reg__max_depth": [12, 20, None],
                "reg__min_samples_split": [2, 5, 10],
                "reg__min_samples_leaf": [1, 2, 4],
                "reg__max_features": ["sqrt", 0.7],
            },
            "random",
        ),
        (
            "GradientBoosting",
            Pipeline([("prep", preprocessor), ("reg", GradientBoostingRegressor(random_state=RANDOM_STATE))]),
            {
                "reg__n_estimators": [120, 200, 300],
                "reg__learning_rate": [0.03, 0.05, 0.1],
                "reg__max_depth": [3, 4, 6],
                "reg__subsample": [0.8, 1.0],
                "reg__min_samples_leaf": [3, 8, 15],
            },
            "random",
        ),
    ]

    results = []
    best_entry = None
    best_estimator = None

    for name, pipe, grid, mode in candidates:
        if mode == "grid":
            search = GridSearchCV(pipe, grid, cv=5, scoring="neg_mean_absolute_error", n_jobs=-1)
        else:
            search = RandomizedSearchCV(
                pipe, grid, n_iter=18, cv=5, scoring="neg_mean_absolute_error", random_state=RANDOM_STATE, n_jobs=-1
            )
        search.fit(X_train, y_train_log)
        preds_log = search.predict(X_test)
        preds_inr = np.expm1(np.clip(preds_log, 0, 12))

        mae_log = float(mean_absolute_error(y_test_log, preds_log))
        r2_log = float(r2_score(y_test_log, preds_log))
        mae_inr = float(mean_absolute_error(y_test_inr, preds_inr))
        rmse_inr = float(np.sqrt(mean_squared_error(y_test_inr, preds_inr)))
        r2_inr = float(r2_score(y_test_inr, preds_inr))
        mape_median = float(np.median(np.abs((y_test_inr - preds_inr) / np.maximum(y_test_inr, 1.0))) * 100.0)

        entry = {
            "model": name,
            "best_params": {k.replace("reg__", ""): v for k, v in search.best_params_.items()},
            "cv_mae_log": round(float(-search.best_score_), 4),
            "test_mae_log": round(mae_log, 4),
            "test_r2_log": round(r2_log, 4),
            "test_mae_inr": round(mae_inr, 2),
            "test_rmse_inr": round(rmse_inr, 2),
            "test_r2_inr": round(r2_inr, 4),
            "test_median_ape_pct": round(mape_median, 1),
        }
        results.append(entry)

        if best_entry is None or entry["test_mae_log"] < best_entry["test_mae_log"]:
            best_entry = entry
            best_estimator = search.best_estimator_

    # Compute value-gap skincare/beauty opportunities across India catalog
    ind["predicted_price_inr"] = np.expm1(np.clip(best_estimator.predict(X), 0, 12))
    ind["value_gap_pct"] = ((ind["predicted_price_inr"] - ind["price_inr"]) / np.maximum(ind["predicted_price_inr"], 1.0)) * 100.0
    gap_df = ind[(ind["rating"].fillna(0) >= 4.3) & (ind["review_count"].fillna(0) >= 20) & (ind["value_gap_pct"] >= 25)].sort_values("value_gap_pct", ascending=False)

    value_gaps = [
        {
            "product_name": str(r["product_name"])[:70],
            "brand": str(r["brand"]),
            "category": str(r["category"]),
            "website": str(r["website"]),
            "actual_price_inr": round(float(r["price_inr"]), 2),
            "expected_price_inr": round(float(r["predicted_price_inr"]), 2),
            "discount_vs_expected_pct": round(float(r["value_gap_pct"]), 1),
            "rating": round(float(r["rating"]), 2),
            "review_count": int(r["review_count"]),
        }
        for _, r in gap_df.head(12).iterrows()
    ]

    joblib.dump(
        {
            "model": best_estimator,
            "cat_features": cat_features,
            "num_features": num_features,
            "top_forms": top_forms.tolist(),
            "top_types": top_types.tolist(),
            "winner": best_entry["model"],
        },
        MODELS_DIR / "cosmetics_price_model.joblib",
    )

    return {
        "model_name": "India Cosmetics Price Positioning Regressor",
        "artifact": "models/cosmetics_price_model.joblib",
        "data_scope": "india_verified",
        "rows_train": int(len(X_train)),
        "rows_test": int(len(X_test)),
        "target": "log1p(price_inr) -> inverted back to INR",
        "features_categorical": cat_features,
        "features_numerical": num_features,
        "cv_strategy": "5-fold CV optimizing neg_mean_absolute_error on log-price",
        "model_comparison": results,
        "winner": best_entry["model"],
        "winner_metrics": best_entry,
        "value_gap_count": int(len(gap_df)),
        "top_value_gaps": value_gaps,
    }


# ---------------------------------------------------------------------------
# Model 4: Fashion Trend 12-Month Demand Forecasting (Backtested)
# ---------------------------------------------------------------------------
def train_fashion_forecast() -> dict[str, Any]:
    df = pd.read_csv(PROCESSED_DATA_DIR / "fashion_trends_clean.csv")
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    horizon = 12
    forecast_output: dict[str, Any] = {
        "model_name": "Fashion Trend 12-Month Demand Forecast",
        "artifact": "models/fashion_forecast.json",
        "data_scope": "unlabeled_fashion_trend_series",
        "holdout_months": horizon,
        "series": {},
    }

    for col in ["trend_series_1", "trend_series_2"]:
        s = df.set_index("date")[col].astype(float)
        s.index.freq = "MS"
        train = s.iloc[:-horizon]
        test = s.iloc[-horizon:]

        candidates = []

        # Baseline: Seasonal Naive (same month last year)
        sn_preds = train.iloc[-horizon:].values
        candidates.append((
            "SeasonalNaive",
            {},
            sn_preds,
            None,
        ))

        # Holt-Winters configurations
        hw_grid = [
            ("HW_Add_NoDamp", {"trend": "add", "seasonal": "add", "damped_trend": False}),
            ("HW_Add_Damped", {"trend": "add", "seasonal": "add", "damped_trend": True}),
            ("HW_Mul_NoDamp", {"trend": "add", "seasonal": "mul", "damped_trend": False}),
            ("HW_Mul_Damped", {"trend": "add", "seasonal": "mul", "damped_trend": True}),
        ]
        for label, params in hw_grid:
            try:
                fit = ExponentialSmoothing(train, seasonal_periods=12, **params).fit(optimized=True)
                preds = fit.forecast(horizon).values
                candidates.append((label, params, preds, fit))
            except Exception:
                continue

        eval_log = []
        best = None
        for label, params, preds, _ in candidates:
            preds_clip = np.clip(preds, 0, 100)
            mae = float(mean_absolute_error(test.values, preds_clip))
            rmse = float(np.sqrt(mean_squared_error(test.values, preds_clip)))
            mape = float(np.mean(np.abs((test.values - preds_clip) / np.maximum(test.values, 1.0))) * 100.0)
            row = {
                "model": label,
                "params": params,
                "backtest_mae": round(mae, 2),
                "backtest_rmse": round(rmse, 2),
                "backtest_mape_pct": round(mape, 1),
            }
            eval_log.append(row)
            if best is None or row["backtest_mae"] < best["backtest_mae"]:
                best = row

        # Refit winning model on ALL 61 months to forecast next 12 months
        future_dates = pd.date_range(start=s.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
        if best["model"] == "SeasonalNaive":
            future_vals = s.iloc[-horizon:].values
        else:
            final_fit = ExponentialSmoothing(s, seasonal_periods=12, **best["params"]).fit(optimized=True)
            future_vals = final_fit.forecast(horizon).values

        band = 1.28 * best["backtest_rmse"]  # ~80% interval from holdout RMSE
        future_points = [
            {
                "date": dt.strftime("%Y-%m"),
                "forecast": round(float(np.clip(val, 0, 100)), 1),
                "lower_80": round(float(np.clip(val - band, 0, 100)), 1),
                "upper_80": round(float(np.clip(val + band, 0, 100)), 1),
            }
            for dt, val in zip(future_dates, future_vals)
        ]

        forecast_output["series"][col] = {
            "winner": best["model"],
            "winner_metrics": best,
            "model_comparison": eval_log,
            "historical": [{"date": dt.strftime("%Y-%m"), "actual": round(float(v), 1)} for dt, v in s.items()],
            "forecast_12m": future_points,
        }

    (MODELS_DIR / "fashion_forecast.json").write_text(json.dumps(forecast_output, indent=2), encoding="utf-8")

    # Return compact summary for model_metrics.json
    return {
        "model_name": forecast_output["model_name"],
        "artifact": forecast_output["artifact"],
        "data_scope": forecast_output["data_scope"],
        "holdout_months": horizon,
        "series_summary": {
            k: {
                "winner": v["winner"],
                "winner_metrics": v["winner_metrics"],
                "model_comparison": v["model_comparison"],
                "forecast_range": [
                    v["forecast_12m"][0]["date"],
                    v["forecast_12m"][-1]["date"],
                ],
            }
            for k, v in forecast_output["series"].items()
        },
    }


def train_all_models() -> dict[str, Any]:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    metrics = {
        "customer_segmentation": train_customer_segmentation(),
        "pincode_clustering": train_pincode_clustering(),
        "cosmetics_price_model": train_cosmetics_price_model(),
        "fashion_forecast": train_fashion_forecast(),
    }
    (MODELS_DIR / "model_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    summary = train_all_models()
    print("=== ML TRAINING & TUNING SUMMARY ===")
    print(f"1. Customer K-Means: best k={summary['customer_segmentation']['best_k']}, silhouette={summary['customer_segmentation']['best_silhouette']}")
    print(f"2. Pincode K-Means:  best k={summary['pincode_clustering']['best_k']}, silhouette={summary['pincode_clustering']['best_silhouette']}")
    cp = summary["cosmetics_price_model"]
    print(f"3. Price Regressor:  winner={cp['winner']}, test R2(log)={cp['winner_metrics']['test_r2_log']}, MAE=INR {cp['winner_metrics']['test_mae_inr']}, Median APE={cp['winner_metrics']['test_median_ape_pct']}%, value_gaps={cp['value_gap_count']}")
    ff = summary["fashion_forecast"]["series_summary"]
    for sname, sinfo in ff.items():
        print(f"4. Forecast ({sname}): winner={sinfo['winner']}, MAE={sinfo['winner_metrics']['backtest_mae']}, MAPE={sinfo['winner_metrics']['backtest_mape_pct']}%")
