import React from "react";
import {
  BarChart3,
  CheckSquare,
  Database,
  LayoutDashboard,
  Plus,
  Calculator,
  Trash2,
  X,
} from "lucide-react";
import type { ActiveNav, HealthStatus, ProjectSummary } from "../types";

interface SidebarProps {
  activeNav: ActiveNav;
  onSelectNav: (nav: ActiveNav) => void;
  projects: ProjectSummary[];
  activeProjectId: string | null;
  onSelectProject: (id: string) => void;
  onNewProject: () => void;
  onDeleteProject: (id: string) => void;
  health: HealthStatus | null;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const NAV_ITEMS: { id: ActiveNav; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "overview", label: "Launch Overview", icon: LayoutDashboard },
  { id: "financials", label: "Financial Simulator", icon: Calculator },
  { id: "market", label: "Market & ML", icon: BarChart3 },
  { id: "roadmap", label: "90-Day Roadmap", icon: CheckSquare },
  { id: "sources", label: "Sources & Models", icon: Database },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activeNav,
  onSelectNav,
  projects,
  activeProjectId,
  onSelectProject,
  onNewProject,
  onDeleteProject,
  health,
  mobileOpen,
  onCloseMobile,
}) => {
  const llmLabel = health?.llm.gemini_configured
    ? "Gemini Ready"
    : health?.llm.ollama_reachable
      ? "Ollama Local"
      : "Offline Engine";

  const content = (
    <div className="flex h-full flex-col bg-white border-r border-neutral-200">
      {/* Brand Header */}
      <div className="flex items-center justify-between px-4 h-14 border-b border-neutral-200">
        <div className="flex items-center gap-2.5">
          <div className="h-7 w-7 rounded-lg bg-neutral-900 text-white flex items-center justify-center text-xs font-semibold tracking-tight">
            BP
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight text-neutral-900">BizPilot AI</div>
            <div className="text-[10px] text-neutral-500">Launch Intelligence</div>
          </div>
        </div>
        <button
          onClick={onCloseMobile}
          className="lg:hidden p-1 rounded-md text-neutral-500 hover:bg-neutral-100"
          aria-label="Close sidebar"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Primary CTA */}
      <div className="p-3">
        <button
          onClick={() => {
            onNewProject();
            onCloseMobile();
          }}
          className="w-full flex items-center justify-center gap-2 rounded-xl bg-neutral-900 px-3 py-2 text-xs font-medium text-white hover:bg-neutral-800 transition-colors cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" />
          New Launch Plan
        </button>
      </div>

      {/* Navigation Items */}
      <nav className="px-2.5 space-y-0.5">
        <div className="px-2 pb-1 text-[10px] font-medium uppercase tracking-wider text-neutral-400">
          Workspace
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeNav === item.id;
          return (
            <button
              key={item.id}
              onClick={() => {
                onSelectNav(item.id);
                onCloseMobile();
              }}
              className={`w-full flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-xs font-medium transition-colors cursor-pointer ${
                isActive
                  ? "bg-neutral-900 text-white"
                  : "text-neutral-600 hover:bg-neutral-100 hover:text-neutral-900"
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Saved Launch Plans */}
      <div className="mt-5 flex-1 overflow-y-auto px-2.5">
        <div className="px-2 pb-1.5 flex items-center justify-between">
          <span className="text-[10px] font-medium uppercase tracking-wider text-neutral-400">
            Saved Plans
          </span>
          <span className="text-[10px] text-neutral-400 tabular-nums">{projects.length}</span>
        </div>
        {projects.length === 0 ? (
          <p className="px-2 py-2 text-xs text-neutral-400">No saved plans yet.</p>
        ) : (
          <div className="space-y-1">
            {projects.map((p) => {
              const selected = p.id === activeProjectId;
              return (
                <div
                  key={p.id}
                  className={`group flex items-center justify-between rounded-xl px-2.5 py-2 text-xs transition-colors ${
                    selected
                      ? "bg-neutral-100 text-neutral-900 font-medium border border-neutral-200"
                      : "text-neutral-600 hover:bg-neutral-50 hover:text-neutral-900"
                  }`}
                >
                  <button
                    onClick={() => {
                      onSelectProject(p.id);
                      onCloseMobile();
                    }}
                    className="flex-1 text-left truncate cursor-pointer"
                    title={`${p.title} — ₹${p.budget_inr.toLocaleString("en-IN")}`}
                  >
                    <div className="truncate">{p.title}</div>
                    <div className="text-[10px] text-neutral-400 truncate">
                      ₹{p.budget_inr.toLocaleString("en-IN")} · {p.platform}
                    </div>
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteProject(p.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 p-1 rounded-md text-neutral-400 hover:text-red-600 hover:bg-white transition cursor-pointer"
                    title="Delete plan"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Bottom User / Engine Chip */}
      <div className="p-3 border-t border-neutral-200">
        <div className="flex items-center justify-between rounded-xl border border-neutral-200 bg-neutral-50 px-2.5 py-2">
          <div className="flex items-center gap-2 min-w-0">
            <div className="h-7 w-7 rounded-full bg-neutral-900 text-white flex items-center justify-center text-[11px] font-medium shrink-0">
              IN
            </div>
            <div className="min-w-0">
              <div className="text-xs font-medium text-neutral-900 truncate">Founder Studio</div>
              <div className="flex items-center gap-1.5 text-[10px] text-neutral-500">
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    health?.llm.gemini_configured || health?.llm.ollama_reachable
                      ? "bg-emerald-500"
                      : "bg-amber-500"
                  }`}
                />
                <span className="truncate">{llmLabel}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Fixed Desktop Sidebar (hidden under lg) */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:block lg:w-64">
        {content}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/30" onClick={onCloseMobile} />
          <div className="relative w-64 max-w-[80vw] h-full z-10">{content}</div>
        </div>
      )}
    </>
  );
};
