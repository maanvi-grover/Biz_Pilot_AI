import React from "react";
import type { Citation } from "../types";
import { SortableTableCard, StatusPill } from "./SortableTableCard";

interface SourcesPanelProps {
  citations: Citation[];
  modelData: { metrics: any } | null;
  dataQuality: Record<string, any> | null;
}

export const SourcesPanel: React.FC<SourcesPanelProps> = ({ citations, modelData, dataQuality }) => {
  const m = modelData?.metrics || {};
  const modelRows = [
    m.customer_segmentation && {
      model: "Customer K-Means",
      dataset: "customer_behavior_clean.csv (3,900)",
      metric: `Silhouette ${m.customer_segmentation.best_silhouette} (k=${m.customer_segmentation.best_k})`,
      scope: "Global Proxy",
    },
    m.pincode_clustering && {
      model: "Delhi Pincode K-Means",
      dataset: "delhi_enterprises_clean.csv (86 pincodes)",
      metric: `Silhouette ${m.pincode_clustering.best_silhouette} (k=${m.pincode_clustering.best_k})`,
      scope: "Central Delhi Only",
    },
    m.cosmetics_price_model && {
      model: `Price Regressor (${m.cosmetics_price_model.winner})`,
      dataset: "cosmetics_clean.csv (6,841 tr / 1,711 test)",
      metric: `R²(log) ${m.cosmetics_price_model.winner_metrics.test_r2_log} · MAE ₹${m.cosmetics_price_model.winner_metrics.test_mae_inr}`,
      scope: "India Verified",
    },
    m.fashion_forecast && {
      model: `Holt-Winters (${m.fashion_forecast.series_summary?.trend_series_1?.winner})`,
      dataset: "fashion_trends_clean.csv (49 tr / 12 test mo)",
      metric: `MAE ${m.fashion_forecast.series_summary?.trend_series_1?.winner_metrics?.backtest_mae} · MAPE ${m.fashion_forecast.series_summary?.trend_series_1?.winner_metrics?.backtest_mape_pct}%`,
      scope: "Unlabeled Series",
    },
  ].filter(Boolean);

  const dqRows = dataQuality
    ? Object.values(dataQuality).map((d: any) => ({
        file: d.output_file,
        rows: `${Number(d.raw_rows).toLocaleString("en-IN")} → ${Number(d.clean_rows).toLocaleString("en-IN")}`,
        warning: d.scope_warning,
      }))
    : [];

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-medium text-neutral-900">RAG Sources, ML Accuracy & Data Transparency</h2>
        <p className="text-xs text-neutral-500">
          Every claim in your report traces back to ChromaDB chunks, tuned models, or cleaned datasets.
        </p>
      </div>

      <SortableTableCard
        title="Retrieved RAG Citations for This Plan"
        subtitle="Indexed locally with all-MiniLM-L6-v2 inside ChromaDB"
        rows={citations}
        searchKeys={["citation_id", "source_file", "text", "domain"]}
        columns={[
          {
            key: "citation_id",
            label: "ID",
            render: (r) => (
              <span className="rounded-md bg-neutral-900 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                {r.citation_id}
              </span>
            ),
          },
          { key: "source_file", label: "Source File" },
          {
            key: "scope_badge",
            label: "Scope",
            render: (r) => (
              <StatusPill
                label={r.scope_badge}
                tone={
                  String(r.scope_badge).includes("India")
                    ? "green"
                    : String(r.scope_badge).includes("Playbook")
                      ? "amber"
                      : "gray"
                }
              />
            ),
          },
          { key: "similarity_score", label: "Sim", align: "right", render: (r) => r.similarity_score.toFixed(2) },
          { key: "text", label: "Excerpt", sortable: false, render: (r) => <span className="line-clamp-2 max-w-md text-neutral-600">{r.text}</span> },
        ]}
      />

      {modelRows.length > 0 && (
        <SortableTableCard
          title="Tuned ML Models Evaluation Summary"
          rows={modelRows as any[]}
          columns={[
            { key: "model", label: "Model" },
            { key: "dataset", label: "Dataset & Split" },
            { key: "metric", label: "Held-Out / Tuning Metric" },
            { key: "scope", label: "Scope", render: (r) => <StatusPill label={r.scope} tone="gray" /> },
          ]}
        />
      )}

      {dqRows.length > 0 && (
        <SortableTableCard
          title="Dataset Cleaning & Scope Caveats"
          rows={dqRows}
          columns={[
            { key: "file", label: "Clean Dataset" },
            { key: "rows", label: "Raw → Clean Rows", align: "right" },
            { key: "warning", label: "Honest Scope Note", sortable: false },
          ]}
        />
      )}
    </div>
  );
};
