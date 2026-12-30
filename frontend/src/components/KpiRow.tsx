import React, { useEffect, useState } from "react";
import { HelpCircle, Maximize2, X } from "lucide-react";

export interface KpiCardItem {
  label: string;
  value: string;
  delta: string;
  tone?: "positive" | "negative" | "neutral";
  tag?: string;
  bars?: number[];
  barLabels?: string[];
  describeBar?: (val: number, label: string, idx: number, all: number[]) => string;
  helpText?: string;
  formula?: string;
}

interface KpiRowProps {
  cards: KpiCardItem[];
}

export const KpiRow: React.FC<KpiRowProps> = ({ cards }) => {
  const [openHelpIdx, setOpenHelpIdx] = useState<number | null>(null);
  const [zoomIdx, setZoomIdx] = useState<number | null>(null);
  const [hoverBarIdx, setHoverBarIdx] = useState<number | null>(null);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setZoomIdx(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const zoomedCard = zoomIdx !== null ? cards[zoomIdx] : null;
  const zoomedBars =
    zoomedCard?.bars && zoomedCard.bars.length > 0
      ? zoomedCard.bars.slice(-12)
      : [35, 42, 38, 50, 56, 62, 58, 70, 76, 82, 88, 95];
  const zoomedMax = Math.max(...zoomedBars.map((v) => Math.abs(v)), 1);
  const activeBarIdx = hoverBarIdx !== null ? hoverBarIdx : zoomedBars.length - 1;
  const activeBarVal = zoomedBars[activeBarIdx] ?? 0;
  const activeBarLabel = zoomedCard?.barLabels?.[activeBarIdx] || `Period ${activeBarIdx + 1}`;
  const activeBarSentence = zoomedCard?.describeBar
    ? zoomedCard.describeBar(activeBarVal, activeBarLabel, activeBarIdx, zoomedBars)
    : `${activeBarLabel}: ${activeBarVal.toLocaleString("en-IN")}`;

  return (
    <>
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3.5">
        {cards.map((card, idx) => {
          const badgeStyle =
            card.tone === "positive"
              ? "bg-emerald-50 text-emerald-700 border-emerald-200"
              : card.tone === "negative"
                ? "bg-red-50 text-red-700 border-red-200"
                : "bg-neutral-100 text-neutral-600 border-neutral-200";

          const rawBars =
            card.bars && card.bars.length > 0
              ? card.bars.slice(-12)
              : [35, 42, 38, 50, 56, 62, 58, 70, 76, 82, 88, 95];
          const maxVal = Math.max(...rawBars.map((v) => Math.abs(v)), 1);
          const isHelpOpen = openHelpIdx === idx;

          return (
            <div
              key={idx}
              onClick={() => {
                setZoomIdx(idx);
                setHoverBarIdx(rawBars.length - 1);
              }}
              className="group relative rounded-2xl border border-neutral-200 bg-white p-4 flex flex-col justify-between transition-all hover:border-neutral-400 hover:shadow-sm cursor-pointer"
              title="Click to zoom in and explore each bar"
            >
              <div>
                <div className="flex items-center justify-between gap-1.5">
                  <div className="flex items-center gap-1 min-w-0">
                    <span className="text-xs font-medium text-neutral-500 truncate">{card.label}</span>
                    {(card.helpText || card.formula) && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setOpenHelpIdx(isHelpOpen ? null : idx);
                        }}
                        className="text-neutral-400 hover:text-neutral-900 transition cursor-pointer shrink-0"
                        title="How is this calculated?"
                        aria-label={`Explain ${card.label}`}
                      >
                        <HelpCircle className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    {card.tag && (
                      <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-md border border-neutral-200 bg-neutral-50 text-neutral-500">
                        {card.tag}
                      </span>
                    )}
                    <Maximize2 className="w-3 h-3 text-neutral-300 group-hover:text-neutral-700 transition" />
                  </div>
                </div>
                <div className="mt-2 flex items-baseline justify-between gap-2">
                  <span className="text-2xl font-semibold tracking-tight text-neutral-900 tabular-nums">
                    {card.value}
                  </span>
                  <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full border shrink-0 tabular-nums ${badgeStyle}`}>
                    {card.delta}
                  </span>
                </div>
              </div>

              {/* Plain-English Formula Popover */}
              {isHelpOpen && (
                <div
                  onClick={(e) => e.stopPropagation()}
                  className="mt-3 rounded-xl border border-neutral-200 bg-neutral-50 p-2.5 text-[11px] text-neutral-700 space-y-1 cursor-default"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-neutral-900">Plain-English Guide</span>
                    <button
                      type="button"
                      onClick={() => setOpenHelpIdx(null)}
                      className="text-neutral-400 hover:text-neutral-900 cursor-pointer"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </div>
                  {card.helpText && <p className="leading-snug text-neutral-600">{card.helpText}</p>}
                  {card.formula && (
                    <div className="rounded-lg bg-white border border-neutral-200 px-2 py-1 font-mono text-[10px] text-neutral-800">
                      {card.formula}
                    </div>
                  )}
                </div>
              )}

              {/* 12-bar Tailwind flex mini chart */}
              <div className="mt-3.5 h-8 flex items-end gap-1" aria-hidden="true">
                {rawBars.map((val, bIdx) => {
                  const hPct = Math.max(12, Math.round((Math.abs(val) / maxVal) * 100));
                  const isLast = bIdx === rawBars.length - 1;
                  return (
                    <div
                      key={bIdx}
                      className={`flex-1 rounded-sm transition-all duration-300 ${
                        val < 0
                          ? "bg-red-300"
                          : isLast
                            ? "bg-neutral-900"
                            : "bg-neutral-200 group-hover:bg-neutral-300"
                      }`}
                      style={{ height: `${hPct}%` }}
                    />
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      {/* Centered Zoom Modal */}
      {zoomedCard && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 backdrop-blur-xs p-4"
          onClick={() => setZoomIdx(null)}
        >
          <div
            className="w-full max-w-2xl rounded-2xl border border-neutral-200 bg-white p-6 shadow-2xl space-y-5"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-medium uppercase tracking-wider text-neutral-400">
                    {zoomedCard.label}
                  </span>
                  {zoomedCard.tag && (
                    <span className="text-[10px] font-medium px-2 py-0.5 rounded-full border border-neutral-200 bg-neutral-50 text-neutral-600">
                      {zoomedCard.tag}
                    </span>
                  )}
                </div>
                <div className="mt-1 flex items-baseline gap-3">
                  <span className="text-3xl font-semibold text-neutral-900 tabular-nums">
                    {zoomedCard.value}
                  </span>
                  <span className="text-xs text-neutral-500">{zoomedCard.delta}</span>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setZoomIdx(null)}
                className="rounded-xl border border-neutral-200 p-2 text-neutral-500 hover:bg-neutral-100 hover:text-neutral-900 cursor-pointer"
                aria-label="Close zoom view"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {zoomedCard.helpText && (
              <p className="text-xs text-neutral-600 leading-relaxed">{zoomedCard.helpText}</p>
            )}

            {/* Plain-English Live Readout Box */}
            <div className="rounded-xl border border-neutral-900/15 bg-neutral-50 px-4 py-3 text-xs text-neutral-800">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-neutral-400 mb-0.5">
                Slide across bars to inspect ({activeBarLabel})
              </div>
              <div className="text-sm font-medium text-neutral-900">{activeBarSentence}</div>
            </div>

            {/* Large Interactive Histogram */}
            <div className="h-52 flex items-end gap-2 border-b border-neutral-200 pb-2 pt-4">
              {zoomedBars.map((val, bIdx) => {
                const hPct = Math.max(10, Math.round((Math.abs(val) / zoomedMax) * 100));
                const isActive = bIdx === activeBarIdx;
                return (
                  <div
                    key={bIdx}
                    onMouseEnter={() => setHoverBarIdx(bIdx)}
                    className="flex-1 h-full flex flex-col justify-end items-center cursor-pointer"
                  >
                    <div
                      className={`w-full rounded-t-md transition-all duration-150 ${
                        val < 0
                          ? isActive
                            ? "bg-red-600"
                            : "bg-red-300"
                          : isActive
                            ? "bg-neutral-900 scale-x-105"
                            : "bg-neutral-300 hover:bg-neutral-500"
                      }`}
                      style={{ height: `${hPct}%` }}
                    />
                  </div>
                );
              })}
            </div>

            <div className="flex items-center gap-2">
              {zoomedBars.map((_, bIdx) => (
                <div
                  key={bIdx}
                  className={`flex-1 text-center text-[11px] tabular-nums ${
                    bIdx === activeBarIdx ? "font-semibold text-neutral-900" : "text-neutral-400"
                  }`}
                >
                  {zoomedCard.barLabels?.[bIdx] || `M${bIdx + 1}`}
                </div>
              ))}
            </div>

            {zoomedCard.formula && (
              <div className="rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 font-mono text-[11px] text-neutral-700">
                Formula: {zoomedCard.formula}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
};
