import React, { useEffect, useState } from "react";
import { Maximize2, X } from "lucide-react";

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
  const [zoomOpen, setZoomOpen] = useState(false);
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setZoomOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const activeRange = ranges.find((r) => r.key === activeKey) || ranges[0];
  if (!activeRange) return null;

  const maxTotal = Math.max(
    ...activeRange.data.map((d) => Math.max(0, d.primary) + Math.max(0, d.secondary)),
    1
  );

  const selectedIdx = hoverIdx !== null && hoverIdx < activeRange.data.length ? hoverIdx : activeRange.data.length - 1;
  const selectedBar = activeRange.data[selectedIdx];

  const renderBars = (heightClass: string, maxWClass: string, interactive: boolean) => (
    <>
      <div className={`${heightClass} flex items-end gap-2 sm:gap-3 border-b border-neutral-200 pb-2`}>
        {activeRange.data.map((d, idx) => {
          const p = Math.max(0, d.primary);
          const s = Math.max(0, d.secondary);
          const colTotal = p + s;
          const totalHeightPct = Math.max(4, (colTotal / maxTotal) * 100);
          const primaryShare = colTotal > 0 ? (p / colTotal) * 100 : 50;
          const secondaryShare = colTotal > 0 ? (s / colTotal) * 100 : 50;
          const isHot = interactive && idx === selectedIdx;

          return (
            <div
              key={idx}
              onMouseEnter={() => interactive && setHoverIdx(idx)}
              className={`group relative flex-1 h-full flex flex-col justify-end items-center ${interactive ? "cursor-pointer" : ""}`}
              title={`${d.label} — ${primaryName}: ${formatValue(p)} | ${secondaryName}: ${formatValue(s)}`}
            >
              <div
                className={`w-full ${maxWClass} flex flex-col justify-end gap-0.5 transition-all duration-200 ${isHot ? "scale-x-105" : ""}`}
                style={{ height: `${totalHeightPct}%` }}
              >
                <div
                  className={`w-full rounded-t-md transition-colors ${
                    isHot ? "bg-neutral-500" : "bg-neutral-300 group-hover:bg-neutral-400"
                  }`}
                  style={{ height: `${secondaryShare}%` }}
                />
                <div
                  className={`w-full rounded-b-md transition-colors ${
                    isHot ? "bg-neutral-900 ring-2 ring-neutral-900/20" : "bg-neutral-900 group-hover:bg-neutral-700"
                  }`}
                  style={{ height: `${primaryShare}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      <div className="mt-2 flex items-center gap-2 sm:gap-3">
        {activeRange.data.map((d, idx) => (
          <div
            key={idx}
            className={`flex-1 text-center text-[11px] truncate tabular-nums ${
              interactive && idx === selectedIdx ? "font-semibold text-neutral-900" : "text-neutral-500"
            }`}
          >
            {d.label}
          </div>
        ))}
      </div>
    </>
  );

  return (
    <>
      <div
        onClick={() => {
          setHoverIdx(activeRange.data.length - 1);
          setZoomOpen(true);
        }}
        className="group rounded-2xl border border-neutral-200 bg-white p-5 transition-all hover:border-neutral-400 hover:shadow-sm cursor-pointer"
        title="Click to zoom in and slide across bars"
      >
        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold text-neutral-900">{title}</h3>
              <Maximize2 className="w-3.5 h-3.5 text-neutral-300 group-hover:text-neutral-700 transition" />
            </div>
            <div className="mt-1 flex items-center gap-2 text-xs text-neutral-500">
              <span className="font-medium text-neutral-900 tabular-nums">{activeRange.totalLabel}</span>
              <span className="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                {activeRange.deltaLabel}
              </span>
            </div>
          </div>

          {ranges.length > 1 && (
            <div
              onClick={(e) => e.stopPropagation()}
              className="inline-flex rounded-xl border border-neutral-200 bg-neutral-50 p-0.5"
            >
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

        <div className="mt-6">{renderBars("h-48", "max-w-[34px]", false)}</div>

        {/* Legend */}
        <div className="mt-4 flex items-center justify-between text-xs text-neutral-600">
          <div className="flex items-center gap-5">
            <div className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-neutral-900" />
              <span>{primaryName}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-neutral-300" />
              <span>{secondaryName}</span>
            </div>
          </div>
          <span className="text-[11px] text-neutral-400">Click to zoom</span>
        </div>
      </div>

      {/* Centered Zoom Modal */}
      {zoomOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 backdrop-blur-xs p-4"
          onClick={() => setZoomOpen(false)}
        >
          <div
            className="w-full max-w-3xl rounded-2xl border border-neutral-200 bg-white p-6 shadow-2xl space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-base font-semibold text-neutral-900">{title}</h3>
                <p className="text-xs text-neutral-500 mt-0.5">
                  {activeRange.totalLabel} · {activeRange.deltaLabel}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setZoomOpen(false)}
                className="rounded-xl border border-neutral-200 p-2 text-neutral-500 hover:bg-neutral-100 hover:text-neutral-900 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {selectedBar && (
              <div className="rounded-xl border border-neutral-900/15 bg-neutral-50 px-4 py-3 text-xs space-y-1">
                <div className="text-[10px] font-semibold uppercase tracking-wider text-neutral-400">
                  Slide mouse over any bar ({selectedBar.label})
                </div>
                <div className="text-sm text-neutral-900 leading-relaxed">
                  In <strong>{selectedBar.label}</strong>, <strong>{primaryName}</strong> is{" "}
                  <strong>{formatValue(selectedBar.primary)}</strong> (dark bottom block) and{" "}
                  <strong>{secondaryName}</strong> is <strong>{formatValue(selectedBar.secondary)}</strong> (light top block).
                  {selectedBar.primary >= selectedBar.secondary
                    ? ` ${primaryName} stays ahead by ${formatValue(selectedBar.primary - selectedBar.secondary)}.`
                    : ` ${secondaryName} exceeds ${primaryName} by ${formatValue(selectedBar.secondary - selectedBar.primary)}.`}
                </div>
              </div>
            )}

            <div className="pt-2">{renderBars("h-64", "max-w-[44px]", true)}</div>

            <div className="flex items-center gap-5 text-xs text-neutral-600 pt-1">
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
        </div>
      )}
    </>
  );
};
