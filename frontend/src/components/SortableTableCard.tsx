import React, { useMemo, useState } from "react";
import { ArrowDown, ArrowUp, Search } from "lucide-react";

export interface TableColumn<T> {
  key: keyof T & string;
  label: string;
  sortable?: boolean;
  align?: "left" | "right";
  render?: (row: T) => React.ReactNode;
}

interface SortableTableCardProps<T extends Record<string, any>> {
  title: string;
  subtitle?: string;
  columns: TableColumn<T>[];
  rows: T[];
  searchKeys?: (keyof T & string)[];
  filterOptions?: { key: string; label: string; predicate: (row: T) => boolean }[];
  emptyMessage?: string;
}

export function SortableTableCard<T extends Record<string, any>>({
  title,
  subtitle,
  columns,
  rows,
  searchKeys,
  filterOptions,
  emptyMessage = "No matching records found.",
}: SortableTableCardProps<T>) {
  const [query, setQuery] = useState("");
  const [filterIdx, setFilterIdx] = useState(0);
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const handleSort = (key: string) => {
    if (sortKey === key) {
      setSortDir((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  };

  const processed = useMemo(() => {
    const q = query.trim().toLowerCase();
    const activeFilter = filterOptions && filterOptions[filterIdx];

    let list = rows.filter((r) => {
      if (activeFilter && !activeFilter.predicate(r)) return false;
      if (!q) return true;
      const keys = searchKeys || columns.map((c) => c.key);
      return keys.some((k) => String(r[k] ?? "").toLowerCase().includes(q));
    });

    if (sortKey) {
      list = [...list].sort((a, b) => {
        const av = a[sortKey];
        const bv = b[sortKey];
        if (typeof av === "number" && typeof bv === "number") {
          return sortDir === "asc" ? av - bv : bv - av;
        }
        return sortDir === "asc"
          ? String(av ?? "").localeCompare(String(bv ?? ""))
          : String(bv ?? "").localeCompare(String(av ?? ""));
      });
    }
    return list;
  }, [rows, query, filterIdx, filterOptions, searchKeys, columns, sortKey, sortDir]);

  return (
    <div className="rounded-2xl border border-neutral-200 bg-white overflow-hidden">
      {/* Header Toolbar */}
      <div className="p-4 border-b border-neutral-200 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-neutral-900">{title}</h3>
            <span className="rounded-full bg-neutral-100 border border-neutral-200 px-2 py-0.5 text-[11px] font-medium text-neutral-600 tabular-nums">
              {processed.length} rows
            </span>
          </div>
          {subtitle && <p className="mt-0.5 text-xs text-neutral-500">{subtitle}</p>}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-neutral-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search..."
              className="w-44 sm:w-52 rounded-xl border border-neutral-200 bg-neutral-50 pl-8 pr-3 py-1.5 text-xs text-neutral-900 placeholder:text-neutral-400 focus:outline-none focus:border-neutral-400 focus:bg-white transition"
            />
          </div>

          {filterOptions && filterOptions.length > 0 && (
            <button
              onClick={() => setFilterIdx((prev) => (prev + 1) % filterOptions.length)}
              className="rounded-xl border border-neutral-200 bg-white px-3 py-1.5 text-xs font-medium text-neutral-700 hover:bg-neutral-50 transition cursor-pointer"
              title="Cycle filter"
            >
              Filter: {filterOptions[filterIdx].label}
            </button>
          )}
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-neutral-200 bg-neutral-50/70 text-neutral-500">
              {columns.map((col) => {
                const isSorted = sortKey === col.key;
                return (
                  <th
                    key={col.key}
                    className={`py-2.5 px-4 font-medium ${col.align === "right" ? "text-right" : "text-left"}`}
                  >
                    {col.sortable !== false ? (
                      <button
                        onClick={() => handleSort(col.key)}
                        className="inline-flex items-center gap-1 hover:text-neutral-900 cursor-pointer"
                      >
                        <span>{col.label}</span>
                        {isSorted &&
                          (sortDir === "asc" ? (
                            <ArrowUp className="w-3 h-3 text-neutral-900" />
                          ) : (
                            <ArrowDown className="w-3 h-3 text-neutral-900" />
                          ))}
                      </button>
                    ) : (
                      col.label
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody className="divide-y divide-neutral-100">
            {processed.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="py-8 text-center text-xs text-neutral-400">
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              processed.map((row, idx) => (
                <tr key={idx} className="hover:bg-neutral-50/80 transition-colors">
                  {columns.map((col) => (
                    <td
                      key={col.key}
                      className={`py-2.5 px-4 text-neutral-800 ${col.align === "right" ? "text-right tabular-nums" : ""}`}
                    >
                      {col.render ? col.render(row) : String(row[col.key] ?? "—")}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function StatusPill({
  label,
  tone = "gray",
}: {
  label: string;
  tone?: "green" | "amber" | "gray";
}) {
  const cls =
    tone === "green"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : tone === "amber"
        ? "bg-amber-50 text-amber-700 border-amber-200"
        : "bg-neutral-100 text-neutral-600 border-neutral-200";
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${cls}`}>
      {label}
    </span>
  );
}
