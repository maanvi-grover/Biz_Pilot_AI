import React from "react";
import { CheckCircle2, Circle } from "lucide-react";
import type { RoadmapTask } from "../types";

interface RoadmapPanelProps {
  tasks: RoadmapTask[];
  onToggleTask: (taskId: string, completed: boolean) => void;
}

export const RoadmapPanel: React.FC<RoadmapPanelProps> = ({ tasks, onToggleTask }) => {
  const completedCount = tasks.filter((t) => t.completed).length;
  const pct = tasks.length > 0 ? Math.round((completedCount / tasks.length) * 100) : 0;

  // Group by week_label + phase preserving order
  const groups: { key: string; week_label: string; phase: string; items: RoadmapTask[] }[] = [];
  for (const t of tasks) {
    const k = `${t.week_label}::${t.phase}`;
    let g = groups.find((x) => x.key === k);
    if (!g) {
      g = { key: k, week_label: t.week_label, phase: t.phase, items: [] };
      groups.push(g);
    }
    g.items.push(t);
  }

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-neutral-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-medium text-neutral-900">90-Day Launch Roadmap</h2>
            <p className="text-xs text-neutral-500">
              Interactive execution checklist persisted in SQLite. Check off milestones as you launch.
            </p>
          </div>
          <div className="text-right tabular-nums">
            <div className="text-sm font-semibold text-neutral-900">
              {completedCount} / {tasks.length} completed
            </div>
            <div className="text-[11px] text-neutral-500">{pct}% ready</div>
          </div>
        </div>
        <div className="mt-3 h-2 w-full rounded-full bg-neutral-100 overflow-hidden">
          <div
            className="h-full bg-neutral-900 transition-all duration-300"
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>

      <div className="space-y-3">
        {groups.map((g) => (
          <div key={g.key} className="rounded-2xl border border-neutral-200 bg-white p-4">
            <div className="flex items-center gap-2 pb-2.5 border-b border-neutral-100">
              <span className="rounded-lg bg-neutral-900 px-2 py-0.5 text-[11px] font-medium text-white">
                {g.week_label}
              </span>
              <h3 className="text-sm font-semibold text-neutral-900">{g.phase}</h3>
            </div>
            <div className="mt-2.5 space-y-1.5">
              {g.items.map((task) => (
                <button
                  key={task.id}
                  onClick={() => onToggleTask(task.id, !task.completed)}
                  className="w-full flex items-start gap-2.5 rounded-xl px-2.5 py-2 text-left text-xs hover:bg-neutral-50 transition cursor-pointer"
                >
                  {task.completed ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                  ) : (
                    <Circle className="w-4 h-4 text-neutral-300 shrink-0 mt-0.5" />
                  )}
                  <span className={task.completed ? "line-through text-neutral-400" : "text-neutral-800"}>
                    {task.task_title}
                  </span>
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
