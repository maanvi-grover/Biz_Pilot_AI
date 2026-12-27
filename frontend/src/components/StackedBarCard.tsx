import React, { useState } from "react";

export interface StackedBarPoint {
  label: string;
  primary: number;
  secondary: number;
}

export interface StackedBarRange {
  key: string;
  label: string;
  totalLabel: string;
  deltaLabel: string;
  data: StackedBarPoint[];
}

interface StackedBarCardProps {
  title: string;
  primaryName: string;
  secondaryName: string;
  ranges: StackedBarRange[];
  formatValue?: (val: number) => string;
}

export const StackedBarCard: React.FC<StackedBarCardProps> = ({
  title,
  primaryName,
  secondaryName,
  ranges,
  formatValue = (v) => `₹${v.toLocaleString("en-IN")}`,
}) => {
  const [activeKey, setActiveKey] = useState(ranges[0]?.key || "");
  const activeRange = ranges.find((r) => r.key === activeKey) || ranges[0];

  if (!activeRange) return null;

  const maxTotal = Math.max(
    ...activeRange.data.map((d) => Math.max(0, d.primary) + Math.max(0, d.secondary)),
    1
  );

  return (
    <div className="rounded-2xl border border-neutral-200 bg-white p-5">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-neutral-900">{title}</h3>
          <div className="mt-1 flex items-center gap-2 text-xs text-neutral-500">
            <span className="font-medium text-neutral-900 tabular-nums">{activeRange.totalLabel}</span>
            <span className="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
              {activeRange.deltaLabel}
            </span>
          </div>
        </div>

        {/* Segmented Range Picker */}
        {ranges.length > 1 && (
          <div className="inline-flex rounded-xl border border-neutral-200 bg-neutral-50 p-0.5">
            {ranges.map((r) => {
              const active = r.key === activeRange.key;
              return (
                <button
                  key={r.key}
                  onClick={() => setActiveKey(r.key)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer ${
                    active
                      ? "bg-neutral-900 text-white shadow-xs"
                      : "text-neutral-600 hover:text-neutral-900"
                  }`}
                >
                  {r.label}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Pure Tailwind Stacked Bar Chart Body */}
      <div className="mt-6 h-48 flex items-end gap-2 sm:gap-3 border-b border-neutral-200 pb-2">
        {activeRange.data.map((d, idx) => {
          const p = Math.max(0, d.primary);
          const s = Math.max(0, d.secondary);
          const colTotal = p + s;
          const totalHeightPct = Math.max(4, (colTotal / maxTotal) * 100);
          const primaryShare = colTotal > 0 ? (p / colTotal) * 100 : 50;
          const secondaryShare = colTotal > 0 ? (s / colTotal) * 100 : 50;

          return (
            <div
              key={idx}
              className="group relative flex-1 h-full flex flex-col justify-end items-center"
              title={`${d.label} — ${primaryName}: ${formatValue(p)} | ${secondaryName}: ${formatValue(s)}`}
            >
              <div
                className="w-full max-w-[34px] flex flex-col justify-end gap-0.5 transition-all duration-300"
                style={{ height: `${totalHeightPct}%` }}
              >
                <div
                  className="w-full rounded-t-md bg-neutral-300 group-hover:bg-neutral-400 transition-colors"
                  style={{ height: `${secondaryShare}%` }}
                />
                <div
                  className="w-full rounded-b-md bg-neutral-900 group-hover:bg-neutral-700 transition-colors"
                  style={{ height: `${primaryShare}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* X-Axis Labels */}
      <div className="mt-2 flex items-center gap-2 sm:gap-3">
        {activeRange.data.map((d, idx) => (
          <div key={idx} className="flex-1 text-center text-[11px] text-neutral-500 truncate tabular-nums">
            {d.label}
          </div>
        ))}
      </div>

      {/* Legend */}
      <div className="mt-4 flex items-center gap-5 text-xs text-neutral-600">
        <div className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-neutral-900" />
          <span>{primaryName}</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-neutral-300" />
          <span>{secondaryName}</span>
        </div>
      </div>
    </div>
  );
};
