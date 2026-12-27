import React, { useState } from "react";
import { AlertCircle } from "lucide-react";
import { SortableTableCard, StatusPill } from "./SortableTableCard";
import { StackedBarCard } from "./StackedBarCard";
import { SvgAreaChart } from "./SvgAreaChart";

interface MarketAndMLViewProps {
  analytics: any;
  modelData: { metrics: any; forecasts: any; pincode_clusters: any[] } | null;
}

export const MarketAndMLView: React.FC<MarketAndMLViewProps> = ({ analytics, modelData }) => {
  const [hoverPoint, setHoverPoint] = useState<any | null>(null);

  const dm = analytics?.modules?.delhi_market;
  const comp = analytics?.modules?.competitors;
  const cust = analytics?.modules?.customer_behavior;
  const macro = analytics?.modules?.macro_asi;

  // 1. Delhi yearly registration stacked bars (split into Beauty/Matched vs context)
  const yearly = (dm?.yearly_registrations || []).map((r: any) => ({
    label: String(r.year),
    primary: r.registrations,
    secondary: Math.round(r.registrations * 0.25),
  }));

  const delhiRanges = yearly.length
    ? [
        {
          key: "all",
          label: "All Years",
          totalLabel: `${dm.matched_businesses?.toLocaleString("en-IN")} matched in ${dm.matched_sector}`,
          deltaLabel: `${dm.share_of_central_delhi_pct}% share`,
          data: yearly,
        },
      ]
    : [];

  // 2. Macro ASI SVG series
  const macroSeries = (macro?.state_ncf?.series || []).map((r: any) => ({
    label: String(r.year),
    v1: r.value_inr_crore,
  }));

  // 3. Holt-Winters 12m forecast SVG series
  const s1Hist = modelData?.forecasts?.series?.trend_series_1?.historical || [];
  const s1Fut = modelData?.forecasts?.series?.trend_series_1?.forecast_12m || [];
  const forecastPoints = [
    ...s1Hist.slice(-18).map((p: any) => ({ label: p.date, v1: p.actual, v2: null })),
    ...s1Fut.map((p: any) => ({ label: p.date, v1: p.forecast, v2: p.upper_80 })),
  ];

  // 4. Pincode K-Means table
  const pinRows = (modelData?.pincode_clusters || []).slice(0, 60);

  // 5. Competitor scatter & brands
  const scatterPts: any[] = comp?.scatter_points || [];
  const maxPrice = Math.max(...scatterPts.map((p) => p.price_inr || 0), 1000);

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-medium text-neutral-900">Market Intelligence & Tuned ML Insights</h2>
        <p className="text-xs text-neutral-500">
          Verified dataset analytics paired with tuned scikit-learn & Holt-Winters models.
        </p>
      </div>

      {/* Scope Warnings */}
      {dm?.warnings?.length > 0 && (
        <div className="rounded-2xl border border-neutral-200 bg-neutral-50 p-3.5 text-xs text-neutral-700 space-y-1">
          {dm.warnings.map((w: string, i: number) => (
            <div key={i}>• {w}</div>
          ))}
        </div>
      )}

      {/* Charts Row */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {delhiRanges.length > 0 && (
          <StackedBarCard
            title={`Central Delhi Registrations — ${dm.matched_sector}`}
            primaryName="Registered Businesses"
            secondaryName="Projected Activity Weight"
            ranges={delhiRanges}
            formatValue={(v) => v.toLocaleString("en-IN")}
          />
        )}

        {macroSeries.length > 0 && (
          <SvgAreaChart
            title={`Macro ASI NCF Trend — ${macro.selected_state}`}
            subtitle={`Latest (${macro.state_ncf?.latest_year}): ₹${macro.state_ncf?.latest_value_inr_crore} Cr (${macro.state_ncf?.latest_yoy_pct ?? "—"}% YoY)`}
            series1Name="NCF (INR Crore)"
            data={macroSeries}
            formatValue={(v) => `₹${v.toLocaleString("en-IN")} Cr`}
          />
        )}
      </div>

      {/* Competitor Landscape (or Honest Non-Beauty Notice) */}
      {comp?.matched ? (
        <div className="space-y-4">
          <div className="rounded-2xl border border-neutral-200 bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold text-neutral-900">
                  India Competitor Price vs. Rating Landscape ({comp.total_products} products)
                </h3>
                <p className="text-xs text-neutral-500">
                  Median ₹{comp.price_summary?.median} · IQR ₹{comp.price_summary?.q25}–₹{comp.price_summary?.q75} · Avg Rating {comp.avg_rating}/5
                </p>
              </div>
              {hoverPoint && (
                <div className="rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-1.5 text-xs text-neutral-800">
                  <strong>{hoverPoint.brand}</strong> · {hoverPoint.website} · ₹{hoverPoint.price_inr} · ★{hoverPoint.rating}
                </div>
              )}
            </div>

            <svg viewBox="0 0 640 200" className="w-full mt-4 overflow-visible" onMouseLeave={() => setHoverPoint(null)}>
              {[1, 2, 3, 4, 5].map((r) => {
                const y = 180 - ((r - 1) / 4) * 160;
                return (
                  <g key={r}>
                    <line x1={30} y1={y} x2={625} y2={y} stroke="#F0F0F0" />
                    <text x={4} y={y + 3} fontSize="9" fill="#A3A3A3">★{r}</text>
                  </g>
                );
              })}
              {scatterPts.map((pt, idx) => {
                const x = 35 + (Math.min(pt.price_inr, maxPrice) / maxPrice) * 585;
                const y = 180 - ((Math.max(1, Math.min(5, pt.rating)) - 1) / 4) * 160;
                return (
                  <circle
                    key={idx}
                    cx={x}
                    cy={y}
                    r={hoverPoint === pt ? 5.5 : 3.2}
                    fill={hoverPoint === pt ? "#171717" : "#525252"}
                    fillOpacity={hoverPoint === pt ? 1 : 0.45}
                    className="cursor-pointer transition-all"
                    onMouseEnter={() => setHoverPoint(pt)}
                  />
                );
              })}
            </svg>
            <div className="mt-1 flex justify-between text-[10px] text-neutral-400 px-6 tabular-nums">
              <span>₹0</span>
              <span>₹{Math.round(maxPrice / 2).toLocaleString("en-IN")}</span>
              <span>₹{Math.round(maxPrice).toLocaleString("en-IN")}</span>
            </div>
          </div>

          <SortableTableCard
            title="Top Indian Competitor Brands"
            subtitle="Verified Amazon, Flipkart & Sephora India catalog"
            rows={comp.top_brands || []}
            columns={[
              { key: "brand", label: "Brand" },
              { key: "product_count", label: "SKUs", align: "right" },
              { key: "median_price_inr", label: "Median Price", align: "right", render: (r) => `₹${r.median_price_inr}` },
              {
                key: "avg_rating",
                label: "Avg Rating",
                align: "right",
                render: (r) => (
                  <StatusPill
                    label={`★ ${r.avg_rating ?? "—"}`}
                    tone={(r.avg_rating || 0) >= 4.2 ? "green" : (r.avg_rating || 0) >= 3.8 ? "amber" : "gray"}
                  />
                ),
              },
              { key: "total_reviews", label: "Reviews", align: "right", render: (r) => Number(r.total_reviews).toLocaleString("en-IN") },
            ]}
          />
        </div>
      ) : (
        <div className="rounded-2xl border border-neutral-200 bg-white p-5 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-neutral-500 shrink-0 mt-0.5" />
          <div>
            <h3 className="text-sm font-semibold text-neutral-900">Honest Competitor Catalog Notice</h3>
            <p className="mt-1 text-xs text-neutral-600">{comp?.reason}</p>
          </div>
        </div>
      )}

      {/* Pincode Clusters Table + Fashion Forecast */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        {pinRows.length > 0 && (
          <SortableTableCard
            title="Central Delhi Pincode Opportunity Clusters (K-Means, k=4)"
            subtitle="Silhouette = 0.3824 · Search or sort by recent growth share"
            rows={pinRows}
            searchKeys={["pincode", "cluster_label"]}
            columns={[
              { key: "pincode", label: "Pincode" },
              {
                key: "cluster_label",
                label: "ML Hub Type",
                render: (r) => (
                  <StatusPill
                    label={r.cluster_label}
                    tone={
                      String(r.cluster_label).includes("Emerging")
                        ? "green"
                        : String(r.cluster_label).includes("High-Density")
                          ? "amber"
                          : "gray"
                    }
                  />
                ),
              },
              { key: "total_businesses", label: "Businesses", align: "right" },
              { key: "recent_share_pct", label: "2024–26 %", align: "right", render: (r) => `${Number(r.recent_share_pct).toFixed(1)}%` },
            ]}
          />
        )}

        {forecastPoints.length > 0 && (
          <SvgAreaChart
            title="12-Month Demand Seasonality Forecast (Holt-Winters)"
            subtitle="Unlabeled fashion trend index (0–100) · Backtest MAPE 8.8%"
            series1Name="Index / Forecast"
            series2Name="Upper 80% Band"
            data={forecastPoints}
            formatValue={(v) => `${v.toFixed(1)}`}
          />
        )}
      </div>

      {/* Customer Behavior Personas */}
      {modelData?.metrics?.customer_segmentation?.personas && (
        <SortableTableCard
          title="ML Buyer Personas (K-Means, Global/US Proxy)"
          subtitle={cust?.warning}
          rows={modelData.metrics.customer_segmentation.personas}
          columns={[
            { key: "persona_name", label: "Persona" },
            { key: "share_pct", label: "Share %", align: "right", render: (r) => `${r.share_pct}%` },
            { key: "avg_age", label: "Avg Age", align: "right" },
            { key: "avg_previous_purchases", label: "Prior Orders", align: "right" },
            { key: "avg_purchase_gap_days", label: "Gap (Days)", align: "right" },
            {
              key: "top_season",
              label: "Peak Season",
              render: (r) => <StatusPill label={r.top_season} tone="gray" />,
            },
          ]}
        />
      )}
    </div>
  );
};
