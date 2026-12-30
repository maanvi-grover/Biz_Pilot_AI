import React from "react";
import type { Citation, ProjectDetail, RoadmapTask } from "../types";

interface PrintableReportProps {
  detail: ProjectDetail;
}

export const PrintableReport: React.FC<PrintableReportProps> = ({ detail }) => {
  const { project, report, roadmap_tasks } = detail;
  if (!report) return null;

  const fin = report.finance;
  const ana = report.analytics;
  const strat = report.strategy;
  const base = fin?.scenarios?.base;
  const months: any[] = base?.months || [];
  const unitLabel: string = fin?.inputs_resolved?.unit_label || "orders";

  // SVG 1: 12-Month Revenue vs Total Cost Bars
  const maxBarVal = Math.max(
    ...months.map((m) => Math.max(m.revenue_ex_gst_inr || 0, (m.variable_cost_inr || 0) + (m.fixed_cost_inr || 0) + (m.ad_spend_inr || 0))),
    1
  );

  // SVG 2: Cumulative Profit vs Bank Cash Line
  const allCurveVals = months.flatMap((m) => [m.cumulative_operating_profit_inr || 0, m.closing_cash_inr || 0]);
  const minCurve = Math.min(...allCurveVals, 0);
  const maxCurve = Math.max(...allCurveVals, 1);
  const curveSpan = Math.max(maxCurve - minCurve, 1);
  const cw = 620;
  const ch = 150;
  const toCX = (i: number) => (months.length <= 1 ? cw / 2 : 20 + (i / (months.length - 1)) * (cw - 40));
  const toCY = (v: number) => 15 + ((maxCurve - v) / curveSpan) * (ch - 30);

  const profPts = months.map((m, i) => `${toCX(i).toFixed(1)},${toCY(m.cumulative_operating_profit_inr || 0).toFixed(1)}`).join(" ");
  const cashPts = months.map((m, i) => `${toCX(i).toFixed(1)},${toCY(m.closing_cash_inr || 0).toFixed(1)}`).join(" ");
  const zeroY = minCurve < 0 && maxCurve > 0 ? toCY(0) : null;

  // Group roadmap tasks
  const roadmapGroups: { week_label: string; phase: string; items: RoadmapTask[] }[] = [];
  for (const t of roadmap_tasks) {
    let g = roadmapGroups.find((x) => x.week_label === t.week_label && x.phase === t.phase);
    if (!g) {
      g = { week_label: t.week_label, phase: t.phase, items: [] };
      roadmapGroups.push(g);
    }
    g.items.push(t);
  }

  const macroSeries: any[] = ana?.modules?.macro_asi?.state_ncf?.series || [];
  const allocItems: any[] = fin?.startup_allocation?.items || [];

  return (
    <div className="print-only hidden text-neutral-900 space-y-6 max-w-4xl mx-auto py-4">
      {/* Header Banner */}
      <div className="border-b border-neutral-300 pb-4">
        <div className="text-[10px] font-semibold uppercase tracking-widest text-neutral-500">
          BizPilot AI · Founder Launch Dossier
        </div>
        <h1 className="font-editorial text-3xl font-medium text-neutral-900 mt-1">
          {project.title}
        </h1>
        <p className="text-xs text-neutral-600 mt-1 leading-relaxed">{project.business_idea}</p>
        <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-neutral-700">
          <span className="rounded-full border border-neutral-300 px-2.5 py-0.5">
            Category: <strong>{project.category}</strong>
          </span>
          <span className="rounded-full border border-neutral-300 px-2.5 py-0.5">
            Location: <strong>{project.location}</strong>
          </span>
          <span className="rounded-full border border-neutral-300 px-2.5 py-0.5">
            Startup Budget: <strong>₹{project.budget_inr.toLocaleString("en-IN")}</strong>
          </span>
          <span className="rounded-full border border-neutral-300 px-2.5 py-0.5">
            Platform: <strong>{project.platform}</strong>
          </span>
          <span className="rounded-full border border-neutral-300 px-2.5 py-0.5">
            Verified Data Coverage: <strong>{ana.data_coverage_score}/100</strong>
          </span>
        </div>
      </div>

      {/* Section 1: Plain-English Launch Summary */}
      <section className="break-inside-avoid rounded-2xl border border-neutral-200 p-4 space-y-2">
        <h2 className="font-editorial text-lg font-medium text-neutral-900">
          1. Your Idea in Plain English
        </h2>
        <p className="text-xs leading-relaxed text-neutral-700">{strat.executive_summary}</p>
        <div className="rounded-xl bg-neutral-50 border border-neutral-200 p-3 text-xs text-neutral-800 leading-relaxed">
          <strong>What your numbers mean:</strong> You charge customers{" "}
          <strong>₹{fin.customer_price_inr?.toLocaleString("en-IN")}</strong>{" "}
          (of which <strong>₹{fin.net_selling_price_inr?.toLocaleString("en-IN")}</strong> is your actual revenue and{" "}
          <strong>₹{fin.output_gst_per_unit_inr}</strong> is GST set aside for the government). After paying for
          product/delivery costs and ads, you keep <strong>₹{fin.contribution_after_acquisition_inr}</strong> per sale.
          You need <strong>{fin.break_even_units_incl_acquisition ?? "N/A"} {unitLabel}/month</strong> just to cover
          your monthly fixed bills (₹{fin.operating_expenses?.monthly_fixed_cost_inr?.toLocaleString("en-IN")}).
        </div>
      </section>

      {/* Section 2: Financial Snapshot & Diagrams */}
      <section className="space-y-4">
        <h2 className="font-editorial text-lg font-medium text-neutral-900 border-b border-neutral-200 pb-1">
          2. Financial Plan & Visual Diagrams
        </h2>

        <div className="grid grid-cols-4 gap-3 text-xs break-inside-avoid">
          <div className="rounded-xl border border-neutral-200 p-3">
            <div className="text-[10px] text-neutral-500">Net Price (ex-GST)</div>
            <div className="text-lg font-semibold tabular-nums mt-0.5">₹{fin.net_selling_price_inr?.toLocaleString("en-IN")}</div>
            <div className="text-[10px] text-neutral-500 mt-0.5">Gross Margin: {fin.gross_margin_pct}%</div>
          </div>
          <div className="rounded-xl border border-neutral-200 p-3">
            <div className="text-[10px] text-neutral-500">Profit Left / Sale</div>
            <div className="text-lg font-semibold tabular-nums mt-0.5">₹{fin.contribution_after_acquisition_inr}</div>
            <div className="text-[10px] text-neutral-500 mt-0.5">After COGS, delivery & ads</div>
          </div>
          <div className="rounded-xl border border-neutral-200 p-3">
            <div className="text-[10px] text-neutral-500">Break-Even Target</div>
            <div className="text-lg font-semibold tabular-nums mt-0.5">
              {fin.break_even_units_incl_acquisition ?? "N/A"}/mo
            </div>
            <div className="text-[10px] text-neutral-500 mt-0.5">{unitLabel} needed monthly</div>
          </div>
          <div className="rounded-xl border border-neutral-200 p-3">
            <div className="text-[10px] text-neutral-500">Year-1 Op. Profit (Base)</div>
            <div className="text-lg font-semibold tabular-nums mt-0.5">
              ₹{Math.round(base?.year1_operating_profit_inr || 0).toLocaleString("en-IN")}
            </div>
            <div className="text-[10px] text-neutral-500 mt-0.5">
              {base?.cash_investment_payback_month ? `Cash payback: Month ${base.cash_investment_payback_month}` : "Payback > 12 months"}
            </div>
          </div>
        </div>

        {/* Diagram 1: 12-Month Revenue vs Cost SVG */}
        {months.length > 0 && (
          <div className="break-inside-avoid rounded-2xl border border-neutral-200 p-4 space-y-2">
            <div className="flex justify-between items-center">
              <div>
                <div className="text-xs font-semibold text-neutral-900">
                  Diagram A: Monthly Sales (ex-GST) vs. Total Monthly Costs (M1–M12)
                </div>
                <div className="text-[10px] text-neutral-500">
                  Dark bar = money coming in (sales excluding GST). Light bar = total costs (product, shipping, fixed bills, ads).
                </div>
              </div>
              <div className="flex gap-3 text-[10px] text-neutral-600">
                <span className="flex items-center gap-1"><span className="inline-block w-2 h-2 bg-neutral-900 rounded-xs" /> Sales</span>
                <span className="flex items-center gap-1"><span className="inline-block w-2 h-2 bg-neutral-300 rounded-xs" /> Costs</span>
              </div>
            </div>
            <svg viewBox="0 0 620 140" className="w-full">
              <line x1={15} y1={115} x2={605} y2={115} stroke="#D4D4D4" strokeWidth="1" />
              {months.map((m, i) => {
                const slot = 590 / months.length;
                const x = 18 + i * slot;
                const bw = Math.max(8, slot * 0.34);
                const rev = m.revenue_ex_gst_inr || 0;
                const cost = (m.variable_cost_inr || 0) + (m.fixed_cost_inr || 0) + (m.ad_spend_inr || 0);
                const hRev = Math.max(2, (rev / maxBarVal) * 95);
                const hCost = Math.max(2, (cost / maxBarVal) * 95);
                return (
                  <g key={i}>
                    <rect x={x} y={115 - hRev} width={bw} height={hRev} rx="2" fill="#171717" />
                    <rect x={x + bw + 2} y={115 - hCost} width={bw} height={hCost} rx="2" fill="#D4D4D4" />
                    <text x={x + bw} y={130} fontSize="9" textAnchor="middle" fill="#737373">
                      {m.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        )}

        {/* Diagram 2: Cumulative Profit vs Bank Cash SVG */}
        {months.length > 0 && (
          <div className="break-inside-avoid rounded-2xl border border-neutral-200 p-4 space-y-2">
            <div className="flex justify-between items-center">
              <div>
                <div className="text-xs font-semibold text-neutral-900">
                  Diagram B: Profit on Paper vs. Actual Bank Cash (M1–M12)
                </div>
                <div className="text-[10px] text-neutral-500">
                  Solid line = cumulative operating profit. Dashed line = cash actually sitting in your bank after payment delays.
                </div>
              </div>
              <div className="flex gap-3 text-[10px] text-neutral-600">
                <span>— Profit</span>
                <span>-- Bank Cash</span>
              </div>
            </div>
            <svg viewBox={`0 0 ${cw} ${ch}`} className="w-full">
              {zeroY !== null && (
                <line x1={20} y1={zeroY} x2={cw - 20} y2={zeroY} stroke="#E5E5E5" strokeDasharray="3 3" />
              )}
              <polyline fill="none" stroke="#171717" strokeWidth="2" points={profPts} />
              <polyline fill="none" stroke="#737373" strokeWidth="2" strokeDasharray="5 4" points={cashPts} />
            </svg>
          </div>
        )}

        {/* Diagram 3: Where Your Startup Budget Goes */}
        <div className="break-inside-avoid rounded-2xl border border-neutral-200 p-4 space-y-2.5">
          <div className="text-xs font-semibold text-neutral-900">
            Diagram C: Where Your ₹{project.budget_inr.toLocaleString("en-IN")} Budget Goes
          </div>
          <div className="space-y-1.5">
            {allocItems.filter((x) => x.amount_inr > 0).map((item, idx) => (
              <div key={idx} className="grid grid-cols-12 items-center gap-2 text-[11px]">
                <div className="col-span-5 text-neutral-700 truncate">{item.category}</div>
                <div className="col-span-5 h-2.5 rounded-full bg-neutral-100 overflow-hidden">
                  <div className="h-full bg-neutral-900 rounded-full" style={{ width: `${Math.min(100, item.share_pct)}%` }} />
                </div>
                <div className="col-span-2 text-right font-medium tabular-nums">
                  ₹{Number(item.amount_inr).toLocaleString("en-IN")} ({item.share_pct}%)
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 3: Strategy & Market Analysis */}
      <section className="space-y-3">
        <h2 className="font-editorial text-lg font-medium text-neutral-900 border-b border-neutral-200 pb-1">
          3. Market, Competitors, Customers & Marketing Plan
        </h2>
        <div className="grid grid-cols-2 gap-3 text-xs">
          {[
            ["Market Opportunity", strat.market_research],
            ["Competitors & Pricing", strat.competitor_analysis],
            ["Target Customer", strat.target_customer_analysis],
            ["How to Market & Sell", strat.marketing_strategy],
          ].map(([t, b], i) => (
            <div key={i} className="break-inside-avoid rounded-xl border border-neutral-200 p-3.5 space-y-1">
              <div className="font-semibold text-neutral-900">{t}</div>
              <p className="text-[11px] leading-relaxed text-neutral-700 whitespace-pre-wrap">{b}</p>
            </div>
          ))}
        </div>

        {macroSeries.length > 0 && (
          <div className="break-inside-avoid rounded-xl border border-neutral-200 p-3 text-[11px] text-neutral-700">
            <strong>Regional Industrial Growth ({ana.modules.macro_asi.selected_state}):</strong> Latest ASI NCF recorded{" "}
            <strong>₹{ana.modules.macro_asi.state_ncf?.latest_value_inr_crore} Crore</strong> in{" "}
            {ana.modules.macro_asi.state_ncf?.latest_year} ({ana.modules.macro_asi.state_ncf?.latest_yoy_pct ?? "—"}% YoY).
          </div>
        )}
      </section>

      {/* Section 4: 90-Day Step-by-Step Action Plan */}
      <section className="space-y-3">
        <h2 className="font-editorial text-lg font-medium text-neutral-900 border-b border-neutral-200 pb-1">
          4. Your 90-Day Step-by-Step Launch Checklist
        </h2>
        <div className="grid grid-cols-2 gap-3 text-xs">
          {roadmapGroups.map((g, gi) => (
            <div key={gi} className="break-inside-avoid rounded-xl border border-neutral-200 p-3.5 space-y-1.5">
              <div className="font-semibold text-neutral-900">
                {g.week_label} — {g.phase}
              </div>
              <ul className="space-y-1 text-[11px] text-neutral-700">
                {g.items.map((t) => (
                  <li key={t.id}>
                    {t.completed ? "[✓]" : "[ ]"} {t.task_title}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* Section 5: Key Risks & Sources */}
      <section className="break-inside-avoid rounded-2xl border border-neutral-200 p-4 space-y-2 text-xs">
        <h2 className="font-editorial text-base font-medium text-neutral-900">
          5. Important Risks, Sources & Disclaimers
        </h2>
        <ul className="list-disc pl-4 space-y-1 text-[11px] text-neutral-700">
          {strat.risks_and_next_actions.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
        <div className="pt-2 border-t border-neutral-200 text-[10px] text-neutral-500">
          <strong>Sources Cited:</strong>{" "}
          {report.citations.slice(0, 8).map((c: Citation) => `[${c.citation_id}] ${c.source_file} (${c.scope_badge})`).join(" · ")}
        </div>
        <div className="text-[10px] text-neutral-500">
          <strong>Note:</strong> Financial projections use estimated startup presets alongside verified dataset benchmarks. Always verify GST registration, Input Tax Credit, and licensing with a Chartered Accountant.
        </div>
      </section>
    </div>
  );
};
