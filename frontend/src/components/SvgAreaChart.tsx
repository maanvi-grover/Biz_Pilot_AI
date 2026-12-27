import React, { useState } from "react";

export interface SvgSeriesPoint {
  label: string;
  v1: number;
  v2?: number | null;
}

interface SvgAreaChartProps {
  title: string;
  subtitle?: string;
  series1Name: string;
  series2Name?: string;
  data: SvgSeriesPoint[];
  formatValue?: (v: number) => string;
  height?: number;
}

export const SvgAreaChart: React.FC<SvgAreaChartProps> = ({
  title,
  subtitle,
  series1Name,
  series2Name,
  data,
  formatValue = (v) => `₹${v.toLocaleString("en-IN")}`,
  height = 200,
}) => {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  if (!data || data.length === 0) return null;

  const w = 640;
  const h = height;
  const padX = 16;
  const padY = 18;

  const allVals = data.flatMap((d) => (d.v2 !== undefined && d.v2 !== null ? [d.v1, d.v2] : [d.v1]));
  const minV = Math.min(...allVals, 0);
  const maxV = Math.max(...allVals, 1);
  const span = Math.max(maxV - minV, 1);

  const toX = (i: number) =>
    data.length === 1 ? w / 2 : padX + (i / (data.length - 1)) * (w - padX * 2);
  const toY = (v: number) => padY + ((maxV - v) / span) * (h - padY * 2);

  const pts1 = data.map((d, i) => `${toX(i).toFixed(1)},${toY(d.v1).toFixed(1)}`).join(" ");
  const area1 = `${toX(0).toFixed(1)},${toY(minV).toFixed(1)} ${pts1} ${toX(data.length - 1).toFixed(1)},${toY(minV).toFixed(1)}`;

  const hasSeries2 = Boolean(series2Name) && data.some((d) => d.v2 !== undefined && d.v2 !== null);
  const pts2 = hasSeries2
    ? data
        .map((d, i) => (d.v2 !== undefined && d.v2 !== null ? `${toX(i).toFixed(1)},${toY(d.v2).toFixed(1)}` : null))
        .filter(Boolean)
        .join(" ")
    : "";

  const zeroY = minV < 0 && maxV > 0 ? toY(0) : null;
  const hovered = hoverIdx !== null ? data[hoverIdx] : null;

  return (
    <div className="rounded-2xl border border-neutral-200 bg-white p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-neutral-900">{title}</h3>
          {subtitle && <p className="mt-0.5 text-xs text-neutral-500">{subtitle}</p>}
        </div>
        <div className="flex items-center gap-4 text-xs text-neutral-600">
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-neutral-900" />
            {series1Name}
          </span>
          {hasSeries2 && (
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-neutral-400" />
              {series2Name}
            </span>
          )}
        </div>
      </div>

      <div className="mt-4 relative">
        {hovered && hoverIdx !== null && (
          <div className="mb-2 flex flex-wrap items-center gap-3 text-xs bg-neutral-50 border border-neutral-200 rounded-xl px-3 py-1.5">
            <span className="font-semibold text-neutral-900">{hovered.label}</span>
            <span className="text-neutral-700 tabular-nums">
              {series1Name}: <strong>{formatValue(hovered.v1)}</strong>
            </span>
            {hasSeries2 && hovered.v2 !== undefined && hovered.v2 !== null && (
              <span className="text-neutral-600 tabular-nums">
                {series2Name}: <strong>{formatValue(hovered.v2)}</strong>
              </span>
            )}
          </div>
        )}

        <svg
          viewBox={`0 0 ${w} ${h}`}
          className="w-full overflow-visible"
          onMouseLeave={() => setHoverIdx(null)}
        >
          <defs>
            <linearGradient id="bwAreaGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#171717" stopOpacity="0.12" />
              <stop offset="100%" stopColor="#171717" stopOpacity="0.0" />
            </linearGradient>
          </defs>

          {/* Faint horizontal grid */}
          {[0.2, 0.4, 0.6, 0.8].map((f) => {
            const gy = padY + f * (h - padY * 2);
            return (
              <line
                key={f}
                x1={padX}
                y1={gy}
                x2={w - padX}
                y2={gy}
                stroke="#F0F0F0"
                strokeWidth="1"
              />
            );
          })}

          {/* Zero line if values cross 0 */}
          {zeroY !== null && (
            <line
              x1={padX}
              y1={zeroY}
              x2={w - padX}
              y2={zeroY}
              stroke="#D4D4D4"
              strokeDasharray="4 4"
              strokeWidth="1"
            />
          )}

          {/* Area & Polylines */}
          <polygon points={area1} fill="url(#bwAreaGrad)" />
          <polyline
            fill="none"
            stroke="#171717"
            strokeWidth="2"
            strokeLinejoin="round"
            strokeLinecap="round"
            points={pts1}
          />
          {hasSeries2 && (
            <polyline
              fill="none"
              stroke="#737373"
              strokeWidth="2"
              strokeDasharray="5 4"
              strokeLinejoin="round"
              strokeLinecap="round"
              points={pts2}
            />
          )}

          {/* Interactive vertical hover hitboxes + dots */}
          {data.map((d, i) => {
            const x = toX(i);
            const y1 = toY(d.v1);
            const isHot = hoverIdx === i;
            return (
              <g key={i} onMouseEnter={() => setHoverIdx(i)} className="cursor-pointer">
                <rect
                  x={x - w / (data.length * 2)}
                  y={0}
                  width={w / data.length}
                  height={h}
                  fill="transparent"
                />
                <circle
                  cx={x}
                  cy={y1}
                  r={isHot ? 4.5 : 2.5}
                  fill={isHot ? "#171717" : "#FFFFFF"}
                  stroke="#171717"
                  strokeWidth="1.5"
                />
                {hasSeries2 && d.v2 !== undefined && d.v2 !== null && (
                  <circle
                    cx={x}
                    cy={toY(d.v2)}
                    r={isHot ? 4 : 2}
                    fill={isHot ? "#737373" : "#FFFFFF"}
                    stroke="#737373"
                    strokeWidth="1.5"
                  />
                )}
              </g>
            );
          })}
        </svg>

        <div className="mt-1 flex justify-between text-[10px] text-neutral-400 px-1 tabular-nums">
          <span>{data[0]?.label}</span>
          {data.length > 2 && <span>{data[Math.floor(data.length / 2)]?.label}</span>}
          <span>{data[data.length - 1]?.label}</span>
        </div>
      </div>
    </div>
  );
};
