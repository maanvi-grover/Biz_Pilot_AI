import React, { useEffect, useState } from "react";
import { RotateCcw, SlidersHorizontal } from "lucide-react";
import { simulateFinance } from "../api/client";
import type { ScenarioKey } from "../types";
import { KpiRow, type KpiCardItem } from "./KpiRow";
import { SortableTableCard, StatusPill } from "./SortableTableCard";
import { StackedBarCard } from "./StackedBarCard";
import { SvgAreaChart } from "./SvgAreaChart";

interface FinancialSimulatorProps {
  initialFinance: any;
  category: string;
  platform: string;
  budgetInr: number;
  idea: string;
}

export const FinancialSimulator: React.FC<FinancialSimulatorProps> = ({
  initialFinance,
  category,
  platform,
  budgetInr,
  idea,
}) => {
  const [fin, setFin] = useState<any>(initialFinance);
  const [scenario, setScenario] = useState<ScenarioKey>("base");
  const [simLoading, setSimLoading] = useState(false);
  const [simError, setSimError] = useState<string | null>(null);

  // Slider state
  const [price, setPrice] = useState<number>(initialFinance.customer_price_inr || 699);
  const [gstRate, setGstRate] = useState<number>(initialFinance.inputs_resolved?.gst_rate_pct ?? 18);
  const [priceInclGst, setPriceInclGst] = useState<boolean>(initialFinance.inputs_resolved?.price_includes_gst ?? true);
  const [gstRegistered, setGstRegistered] = useState<boolean>(initialFinance.inputs_resolved?.gst_registered ?? true);
  const [cogs, setCogs] = useState<number>(initialFinance.cogs_per_unit_inr || 200);
  const [cac, setCac] = useState<number>(initialFinance.unit_economics?.new_customer_cac_inr ?? 190);
  const [fixedCost, setFixedCost] = useState<number>(initialFinance.operating_expenses?.monthly_fixed_cost_inr ?? 6500);
  const [adSpend, setAdSpend] = useState<number>(
    Math.round((initialFinance.startup_allocation?.allocated_marketing_budget_inr || 48000) / 12)
  );

  // Reset if project changes
  useEffect(() => {
    setFin(initialFinance);
    setPrice(initialFinance.customer_price_inr || 699);
    setGstRate(initialFinance.inputs_resolved?.gst_rate_pct ?? 18);
    setPriceInclGst(initialFinance.inputs_resolved?.price_includes_gst ?? true);
    setGstRegistered(initialFinance.inputs_resolved?.gst_registered ?? true);
    setCogs(initialFinance.cogs_per_unit_inr || 200);
    setCac(initialFinance.unit_economics?.new_customer_cac_inr ?? 190);
    setFixedCost(initialFinance.operating_expenses?.monthly_fixed_cost_inr ?? 6500);
    setAdSpend(Math.round((initialFinance.startup_allocation?.allocated_marketing_budget_inr || 48000) / 12));
    setSimError(null);
  }, [initialFinance]);

  const runSimulation = async (overrides: Partial<{
    price: number;
    gstRate: number;
    priceInclGst: boolean;
    gstRegistered: boolean;
    cogs: number;
    cac: number;
    fixedCost: number;
    adSpend: number;
  }> = {}) => {
    setSimLoading(true);
    setSimError(null);
    try {
      const updated = await simulateFinance({
        category,
        platform,
        budget_inr: budgetInr,
        idea,
        selling_price_inr: overrides.price ?? price,
        gst_rate_pct: overrides.gstRate ?? gstRate,
        price_includes_gst: overrides.priceInclGst ?? priceInclGst,
        gst_registered: overrides.gstRegistered ?? gstRegistered,
        cogs_per_unit_inr: overrides.cogs ?? cogs,
        estimated_cac_inr: overrides.cac ?? cac,
        monthly_fixed_cost_inr: overrides.fixedCost ?? fixedCost,
        monthly_ad_spend_inr: overrides.adSpend ?? adSpend,
      });
      setFin(updated);
    } catch (err: any) {
      setSimError(err.message || "Simulation error");
    } finally {
      setSimLoading(false);
    }
  };

  const sc = fin.scenarios?.[scenario] || fin.scenarios?.base;
  const months: any[] = sc?.months || [];
  const unitLabel: string = fin.inputs_resolved?.unit_label || "orders";
  const isZeroInv = fin.inputs_resolved?.business_archetype === "service_agency" || fin.working_capital?.inventory_days === 0;

  const kpis: KpiCardItem[] = [
    {
      label: isZeroInv ? `Fee / Retainer (ex-GST)` : "Net Price (ex-GST)",
      value: `₹${fin.net_selling_price_inr?.toLocaleString("en-IN")}`,
      delta: `GST ₹${fin.output_gst_per_unit_inr}`,
      tone: "neutral",
      tag: fin.inputs_resolved?.price_source_tag === "external_benchmark" ? "Dataset" : "Input/Est.",
      bars: months.map((m) => m.units_sold),
    },
    {
      label: "Contrib. After Acq.",
      value: `₹${fin.contribution_after_acquisition_inr?.toLocaleString("en-IN")}`,
      delta: `${fin.unit_economics?.contribution_after_acquisition_margin_pct}% margin`,
      tone: fin.contribution_after_acquisition_inr > 0 ? "positive" : "negative",
      tag: isZeroInv ? `Per ${unitLabel.replace(/s$/, "")}` : "Per Order",
      bars: months.map((m) => m.contribution_inr),
    },
    {
      label: `Break-Even (${unitLabel})`,
      value: fin.break_even_units_incl_acquisition !== null ? `${fin.break_even_units_incl_acquisition}/mo` : "N/A",
      delta: fin.break_even_revenue_ex_gst_inr !== null ? `₹${Math.round(fin.break_even_revenue_ex_gst_inr).toLocaleString("en-IN")}` : "Negative",
      tone: fin.break_even_units_incl_acquisition !== null ? "neutral" : "negative",
      tag: isZeroInv ? "0 Inventory" : "Ex-GST Rev",
      bars: months.map((m) => m.revenue_ex_gst_inr),
    },
    {
      label: `Y1 Op. Profit (${scenario})`,
      value: `₹${Math.round(sc?.year1_operating_profit_inr || 0).toLocaleString("en-IN")}`,
      delta: sc?.cash_investment_payback_month ? `Cash Payback M${sc.cash_investment_payback_month}` : "No Y1 Payback",
      tone: (sc?.year1_operating_profit_inr || 0) >= 0 ? "positive" : "negative",
      tag: "Pre-Tax",
      bars: months.map((m) => m.operating_profit_inr),
    },
  ];

  // Build StackedBarCard ranges (First 6 months vs Full 12 months)
  const makeBarPoints = (arr: any[]) =>
    arr.map((m) => ({
      label: m.label,
      primary: Math.max(0, Math.round(m.revenue_ex_gst_inr)),
      secondary: Math.max(0, Math.round(m.variable_cost_inr + m.fixed_cost_inr + m.ad_spend_inr)),
    }));

  const m6 = months.slice(0, 6);
  const sumRev = (arr: any[]) => arr.reduce((a, b) => a + (b.revenue_ex_gst_inr || 0), 0);
  const sumProf = (arr: any[]) => arr.reduce((a, b) => a + (b.operating_profit_inr || 0), 0);

  const stackedRanges = [
    {
      key: "12m",
      label: "12m",
      totalLabel: `Y1 Rev (ex-GST): ₹${Math.round(sumRev(months)).toLocaleString("en-IN")}`,
      deltaLabel: `Op. Profit: ₹${Math.round(sumProf(months)).toLocaleString("en-IN")}`,
      data: makeBarPoints(months),
    },
    {
      key: "6m",
      label: "6m",
      totalLabel: `H1 Rev (ex-GST): ₹${Math.round(sumRev(m6)).toLocaleString("en-IN")}`,
      deltaLabel: `Op. Profit: ₹${Math.round(sumProf(m6)).toLocaleString("en-IN")}`,
      data: makeBarPoints(m6),
    },
  ];

  const areaPoints = months.map((m) => ({
    label: m.label,
    v1: Math.round(m.cumulative_operating_profit_inr),
    v2: Math.round(m.closing_cash_inr),
  }));

  const allocRows = (fin.startup_allocation?.items || []).map((item: any) => ({
    category: item.category,
    bucket: item.included_in_initial_launch_expenditure ? "Launch Exp." : "Pool / Reserve",
    share_pct: item.share_pct,
    amount_inr: item.amount_inr,
    tag: item.data_tag,
  }));

  return (
    <div className="space-y-5">
      {/* Scenario Switcher + Live Indicator */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-medium text-neutral-900">Deterministic Financial Simulator</h2>
          <p className="text-xs text-neutral-500">
            All math runs in Python (<code className="text-[11px]">Decimal</code> precision). Revenue excludes GST; presets are estimated assumptions.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-xl border border-neutral-200 bg-white p-0.5">
            {(["conservative", "base", "optimistic"] as ScenarioKey[]).map((key) => (
              <button
                key={key}
                onClick={() => setScenario(key)}
                className={`rounded-lg px-3 py-1 text-xs font-medium capitalize transition cursor-pointer ${
                  scenario === key ? "bg-neutral-900 text-white" : "text-neutral-600 hover:text-neutral-900"
                }`}
              >
                {key}
              </button>
            ))}
          </div>
          <button
            onClick={() => {
              setFin(initialFinance);
              setPrice(initialFinance.customer_price_inr || 699);
              setCogs(initialFinance.cogs_per_unit_inr || 200);
              setCac(initialFinance.unit_economics?.new_customer_cac_inr ?? 190);
              setFixedCost(initialFinance.operating_expenses?.monthly_fixed_cost_inr ?? 6500);
              setAdSpend(Math.round((initialFinance.startup_allocation?.allocated_marketing_budget_inr || 48000) / 12));
              setSimError(null);
            }}
            className="inline-flex items-center gap-1 rounded-xl border border-neutral-200 bg-white px-2.5 py-1.5 text-xs text-neutral-600 hover:bg-neutral-50 cursor-pointer"
            title="Reset sliders"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Reset
          </button>
        </div>
      </div>

      {/* Warnings */}
      {fin.warnings?.length > 0 && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50/80 p-3.5 text-xs text-amber-900 space-y-1">
          {fin.warnings.map((w: string, i: number) => (
            <div key={i}>• {w}</div>
          ))}
        </div>
      )}
      {simError && (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">{simError}</div>
      )}

      {/* 4 KPI Cards */}
      <KpiRow cards={kpis} />

      {/* Interactive Live Sliders */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-neutral-100">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="w-4 h-4 text-neutral-700" />
            <h3 className="text-sm font-semibold text-neutral-900">Live Unit Economics & Budget Controls</h3>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <label className="inline-flex items-center gap-1.5 cursor-pointer text-neutral-700">
              <input
                type="checkbox"
                checked={gstRegistered}
                onChange={(e) => {
                  const next = e.target.checked;
                  setGstRegistered(next);
                  runSimulation({ gstRegistered: next });
                }}
                className="accent-neutral-900"
              />
              GST Registered
            </label>
            <label className="inline-flex items-center gap-1.5 cursor-pointer text-neutral-700">
              <input
                type="checkbox"
                checked={priceInclGst}
                disabled={!gstRegistered}
                onChange={(e) => {
                  const next = e.target.checked;
                  setPriceInclGst(next);
                  runSimulation({ priceInclGst: next });
                }}
                className="accent-neutral-900"
              />
              Price incl. GST
            </label>
            {simLoading && <span className="text-[11px] text-neutral-400">Recalculating…</span>}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
          <div>
            <div className="flex justify-between font-medium text-neutral-700">
              <span>Selling Price</span>
              <span className="tabular-nums text-neutral-900">₹{price.toLocaleString("en-IN")}</span>
            </div>
            <input
              type="range"
              min={100}
              max={5000}
              step={10}
              value={price}
              onChange={(e) => setPrice(Number(e.target.value))}
              onMouseUp={() => runSimulation()}
              onTouchEnd={() => runSimulation()}
              className="w-full mt-1.5 accent-neutral-900 cursor-pointer"
            />
          </div>

          <div>
            <div className="flex justify-between font-medium text-neutral-700">
              <span>COGS / Unit</span>
              <span className="tabular-nums text-neutral-900">₹{cogs.toLocaleString("en-IN")}</span>
            </div>
            <input
              type="range"
              min={0}
              max={2500}
              step={10}
              value={cogs}
              onChange={(e) => setCogs(Number(e.target.value))}
              onMouseUp={() => runSimulation()}
              onTouchEnd={() => runSimulation()}
              className="w-full mt-1.5 accent-neutral-900 cursor-pointer"
            />
          </div>

          <div>
            <div className="flex justify-between font-medium text-neutral-700">
              <span>New Customer CAC</span>
              <span className="tabular-nums text-neutral-900">₹{cac.toLocaleString("en-IN")}</span>
            </div>
            <input
              type="range"
              min={0}
              max={1000}
              step={10}
              value={cac}
              onChange={(e) => setCac(Number(e.target.value))}
              onMouseUp={() => runSimulation()}
              onTouchEnd={() => runSimulation()}
              className="w-full mt-1.5 accent-neutral-900 cursor-pointer"
            />
          </div>

          <div>
            <div className="flex justify-between font-medium text-neutral-700">
              <span>Monthly Ad Spend</span>
              <span className="tabular-nums text-neutral-900">₹{adSpend.toLocaleString("en-IN")}/mo</span>
            </div>
            <input
              type="range"
              min={0}
              max={50000}
              step={500}
              value={adSpend}
              onChange={(e) => setAdSpend(Number(e.target.value))}
              onMouseUp={() => runSimulation()}
              onTouchEnd={() => runSimulation()}
              className="w-full mt-1.5 accent-neutral-900 cursor-pointer"
            />
          </div>

          <div>
            <div className="flex justify-between font-medium text-neutral-700">
              <span>Monthly Fixed OpEx</span>
              <span className="tabular-nums text-neutral-900">₹{fixedCost.toLocaleString("en-IN")}/mo</span>
            </div>
            <input
              type="range"
              min={0}
              max={100000}
              step={500}
              value={fixedCost}
              onChange={(e) => setFixedCost(Number(e.target.value))}
              onMouseUp={() => runSimulation()}
              onTouchEnd={() => runSimulation()}
              className="w-full mt-1.5 accent-neutral-900 cursor-pointer"
            />
          </div>

          <div>
            <div className="flex justify-between font-medium text-neutral-700">
              <span>GST Rate (%)</span>
              <span className="tabular-nums text-neutral-900">{gstRegistered ? `${gstRate}%` : "0% (Unreg.)"}</span>
            </div>
            <input
              type="range"
              min={0}
              max={28}
              step={1}
              disabled={!gstRegistered}
              value={gstRate}
              onChange={(e) => setGstRate(Number(e.target.value))}
              onMouseUp={() => runSimulation()}
              onTouchEnd={() => runSimulation()}
              className="w-full mt-1.5 accent-neutral-900 cursor-pointer disabled:opacity-40"
            />
          </div>
        </div>
      </div>

      {/* Charts Grid: Pure-Tailwind Stacked Bar + SVG Profit vs Cash */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <StackedBarCard
          title="Monthly Revenue (ex-GST) vs. Total Operating Cost"
          primaryName="Revenue (ex-GST)"
          secondaryName="Var + Fixed + Ad Cost"
          ranges={stackedRanges}
        />

        <SvgAreaChart
          title="Cumulative Operating Profit vs. Bank Cash"
          subtitle="Tracks accounting profit separately from cashflow (collection & supplier delays)"
          series1Name="Cum. Operating Profit"
          series2Name="Closing Bank Cash"
          data={areaPoints}
        />
      </div>

      {/* GST ITC, Working Capital & LTV Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-neutral-200 bg-white p-4 text-xs">
          <div className="flex justify-between items-center">
            <span className="font-semibold text-neutral-900">GST Tracking (Y1 Est.)</span>
            <span className="text-[10px] px-2 py-0.5 rounded-full border border-amber-200 bg-amber-50 text-amber-700">
              Verify w/ CA
            </span>
          </div>
          <div className="mt-3 space-y-1.5 tabular-nums">
            <div className="flex justify-between"><span className="text-neutral-500">Output GST / unit</span><span className="font-medium">₹{fin.output_gst_per_unit_inr}</span></div>
            <div className="flex justify-between"><span className="text-neutral-500">M1 Eligible ITC</span><span className="font-medium">₹{fin.gst_tracking?.month1_eligible_input_gst_inr}</span></div>
            <div className="flex justify-between"><span className="text-neutral-500">Y1 Net GST Payable</span><span className="font-semibold text-neutral-900">₹{fin.gst_tracking?.year1_net_gst_payable_inr?.toLocaleString("en-IN")}</span></div>
          </div>
        </div>

        <div className="rounded-2xl border border-neutral-200 bg-white p-4 text-xs">
          <div className="flex justify-between items-center">
            <span className="font-semibold text-neutral-900">Working Capital</span>
            <span className="text-[10px] px-2 py-0.5 rounded-full border border-neutral-200 bg-neutral-50 text-neutral-600">
              CCC: {fin.working_capital?.cash_conversion_cycle_days}d
            </span>
          </div>
          <div className="mt-3 space-y-1.5 tabular-nums">
            <div className="flex justify-between"><span className="text-neutral-500">Inventory Holding</span><span className="font-medium">₹{fin.working_capital?.inventory_value_inr?.toLocaleString("en-IN")}</span></div>
            <div className="flex justify-between"><span className="text-neutral-500">Receivables − Payables</span><span className="font-medium">₹{Math.round((fin.working_capital?.accounts_receivable_inr || 0) - (fin.working_capital?.accounts_payable_inr || 0)).toLocaleString("en-IN")}</span></div>
            <div className="flex justify-between"><span className="text-neutral-500">Net Working Capital</span><span className="font-semibold text-neutral-900">₹{fin.working_capital_requirement_inr?.toLocaleString("en-IN")}</span></div>
          </div>
        </div>

        <div className="rounded-2xl border border-neutral-200 bg-white p-4 text-xs">
          <div className="flex justify-between items-center">
            <span className="font-semibold text-neutral-900">Customer LTV & Payback</span>
            <span className="text-[10px] px-2 py-0.5 rounded-full border border-neutral-200 bg-neutral-50 text-neutral-600">
              Estimated
            </span>
          </div>
          <div className="mt-3 space-y-1.5 tabular-nums">
            <div className="flex justify-between"><span className="text-neutral-500">AOV (ex-GST)</span><span className="font-medium">₹{fin.customer_metrics?.aov_ex_gst_inr}</span></div>
            <div className="flex justify-between"><span className="text-neutral-500">Simplified LTV</span><span className="font-medium">₹{fin.ltv_inr?.toLocaleString("en-IN")}</span></div>
            <div className="flex justify-between"><span className="text-neutral-500">LTV : CAC Ratio</span><span className="font-semibold text-neutral-900">{fin.ltv_cac_ratio ? `${fin.ltv_cac_ratio}×` : "N/A"}</span></div>
          </div>
        </div>
      </div>

      {/* Startup Allocation Sortable Table */}
      <SortableTableCard
        title="Startup Budget Allocation (Exact Sum Check)"
        subtitle={`Total Budget: ₹${fin.startup_allocation?.total_budget_inr?.toLocaleString("en-IN")} · Initial Launch Exp: ₹${fin.initial_launch_expenditure_inr?.toLocaleString("en-IN")} · Actual CapEx: ₹${fin.actual_capex_inr?.toLocaleString("en-IN")}`}
        rows={allocRows}
        columns={[
          { key: "category", label: "Allocation Bucket" },
          {
            key: "bucket",
            label: "Classification",
            render: (r) => (
              <StatusPill
                label={r.bucket}
                tone={r.bucket === "Launch Exp." ? "amber" : "green"}
              />
            ),
          },
          { key: "share_pct", label: "Share %", align: "right", render: (r) => `${r.share_pct}%` },
          { key: "amount_inr", label: "Amount (INR)", align: "right", render: (r) => `₹${Number(r.amount_inr).toLocaleString("en-IN")}` },
        ]}
      />
    </div>
  );
};
