import React from "react";

export interface KpiCardItem {
  label: string;
  value: string;
  delta: string;
  tone?: "positive" | "negative" | "neutral";
  tag?: string;
  bars?: number[];
}

interface KpiRowProps {
  cards: KpiCardItem[];
}

export const KpiRow: React.FC<KpiRowProps> = ({ cards }) => {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3.5">
      {cards.map((card, idx) => {
        const badgeStyle =
          card.tone === "positive"
            ? "bg-emerald-50 text-emerald-700 border-emerald-200"
            : card.tone === "negative"
              ? "bg-red-50 text-red-700 border-red-200"
              : "bg-neutral-100 text-neutral-600 border-neutral-200";

        const rawBars = card.bars && card.bars.length > 0 ? card.bars.slice(-12) : [35, 42, 38, 50, 56, 62, 58, 70, 76, 82, 88, 95];
        const maxVal = Math.max(...rawBars.map((v) => Math.abs(v)), 1);

        return (
          <div
            key={idx}
            className="rounded-2xl border border-neutral-200 bg-white p-4 flex flex-col justify-between transition-colors hover:border-neutral-300"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-neutral-500 truncate">{card.label}</span>
                {card.tag && (
                  <span className="text-[10px] font-medium px-1.5 py-0.5 rounded-md border border-neutral-200 bg-neutral-50 text-neutral-500 shrink-0">
                    {card.tag}
                  </span>
                )}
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
                          : "bg-neutral-200 hover:bg-neutral-400"
                    }`}
                    style={{ height: `${hPct}%` }}
                    title={`${val}`}
                  />
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
};
