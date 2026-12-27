import React, { useEffect, useState } from "react";
import { Download, Menu, Plus, Sparkles } from "lucide-react";
import {
  chatStream,
  deleteProject,
  getDataQuality,
  getHealth,
  getModelMetrics,
  getProject,
  launchStream,
  listProjects,
  toggleRoadmapTask,
} from "./api/client";
import { ChatPane } from "./components/ChatPane";
import { FinancialSimulator } from "./components/FinancialSimulator";
import { KpiRow, type KpiCardItem } from "./components/KpiRow";
import { MarketAndMLView } from "./components/MarketAndMLView";
import { RoadmapPanel } from "./components/RoadmapPanel";
import { Sidebar } from "./components/Sidebar";
import { SourcesPanel } from "./components/SourcesPanel";
import type {
  ActiveNav,
  ChatMessage,
  HealthStatus,
  ProjectDetail,
  ProjectSummary,
  WhatIfResult,
} from "./types";

const STARTERS = [
  {
    label: "Skincare in Delhi · ₹2L · Instagram",
    idea: "Launch a minimalist skincare serum brand in Delhi targeting women aged 18-25 via Instagram",
    category: "Skincare",
    location: "Delhi",
    budget_inr: 200000,
    age_group: "18-25",
    gender: "Female",
    platform: "Instagram",
  },
  {
    label: "Cloud Kitchen in Mumbai · ₹3L · Zomato/Swiggy",
    idea: "Launch a high-protein healthy meal bowl cloud kitchen in Mumbai via Zomato and Swiggy",
    category: "Cloud Kitchen",
    location: "Mumbai",
    budget_inr: 300000,
    age_group: "26-35",
    gender: "All",
    platform: "Zomato/Swiggy",
  },
  {
    label: "D2C Fashion Brand · ₹2.5L · Instagram",
    idea: "Launch an everyday linen streetwear clothing label in Delhi via Instagram and D2C website",
    category: "Fashion",
    location: "Delhi",
    budget_inr: 250000,
    age_group: "18-25",
    gender: "All",
    platform: "Instagram",
  },
];

export function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [detail, setDetail] = useState<ProjectDetail | null>(null);
  const [activeNav, setActiveNav] = useState<ActiveNav>("overview");
  const [mobileOpen, setMobileOpen] = useState(false);

  // Reference ML & data quality
  const [modelData, setModelData] = useState<{ metrics: any; forecasts: any; pincode_clusters: any[] } | null>(null);
  const [dataQuality, setDataQuality] = useState<Record<string, any> | null>(null);

  // New launch composer state
  const [showComposer, setShowComposer] = useState(true);
  const [idea, setIdea] = useState(STARTERS[0].idea);
  const [category, setCategory] = useState(STARTERS[0].category);
  const [location, setLocation] = useState(STARTERS[0].location);
  const [budget, setBudget] = useState<number>(STARTERS[0].budget_inr);
  const [ageGroup, setAgeGroup] = useState(STARTERS[0].age_group);
  const [gender, setGender] = useState(STARTERS[0].gender);
  const [platform, setPlatform] = useState(STARTERS[0].platform);
  const [businessModel, setBusinessModel] = useState("auto");
  const [gstRegistered, setGstRegistered] = useState(true);

  // SSE launch state
  const [isLaunching, setIsLaunching] = useState(false);
  const [launchSteps, setLaunchSteps] = useState<{ step: string; label: string }[]>([]);
  const [launchError, setLaunchError] = useState<string | null>(null);

  // Follow-up chat state
  const [isChatStreaming, setIsChatStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [streamingWhatIf, setStreamingWhatIf] = useState<WhatIfResult | null>(null);

  useEffect(() => {
    getHealth().then(setHealth).catch(() => {});
    getModelMetrics().then(setModelData).catch(() => {});
    getDataQuality().then(setDataQuality).catch(() => {});
    listProjects()
      .then((list) => {
        setProjects(list);
        if (list.length > 0 && list[0].has_report) {
          loadProject(list[0].id);
        }
      })
      .catch(() => {});
  }, []);

  const loadProject = async (id: string) => {
    try {
      const d = await getProject(id);
      setDetail(d);
      setShowComposer(false);
      setActiveNav("overview");
    } catch {
      // ignore
    }
  };

  const handleDeleteProject = async (id: string) => {
    await deleteProject(id);
    const updated = await listProjects();
    setProjects(updated);
    if (detail?.project.id === id) {
      setDetail(null);
      setShowComposer(true);
    }
  };

  const handleLaunch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!idea.trim() || isLaunching) return;
    setIsLaunching(true);
    setLaunchSteps([]);
    setLaunchError(null);

    try {
      await launchStream(
        {
          idea,
          category,
          location,
          budget_inr: budget,
          age_group: ageGroup,
          gender,
          platform,
          business_model: businessModel,
          gst_registered: gstRegistered,
        },
        {
          onStep: (st) => setLaunchSteps((prev) => [...prev, st]),
          onComplete: async (res) => {
            setDetail(res.detail);
            setShowComposer(false);
            setActiveNav("overview");
            const list = await listProjects();
            setProjects(list);
          },
          onError: (msg) => setLaunchError(msg),
        }
      );
    } catch (err: any) {
      setLaunchError(err.message || "Launch failed");
    } finally {
      setIsLaunching(false);
    }
  };

  const handleSendChat = async (question: string) => {
    if (!detail || isChatStreaming) return;
    const pid = detail.project.id;

    const optimisticUser: ChatMessage = {
      id: `tmp-${Date.now()}`,
      role: "user",
      content: question,
      citations: [],
      created_at: new Date().toISOString(),
    };
    setDetail((prev) =>
      prev ? { ...prev, chat_messages: [...prev.chat_messages, optimisticUser] } : prev
    );
    setIsChatStreaming(true);
    setStreamingText("");
    setStreamingWhatIf(null);

    let capturedWhatIf: WhatIfResult | null = null;

    try {
      await chatStream(pid, question, {
        onWhatIf: (wf) => {
          capturedWhatIf = wf;
          setStreamingWhatIf(wf);
        },
        onToken: (tok) => setStreamingText((prev) => prev + tok),
        onDone: (payload) => {
          setDetail((prev) => {
            if (!prev) return prev;
            const savedMsg: ChatMessage = {
              ...payload.message,
              what_if: capturedWhatIf,
            };
            return {
              ...prev,
              chat_messages: [...prev.chat_messages, savedMsg],
            };
          });
          setStreamingText("");
          setStreamingWhatIf(null);
        },
        onError: (msg) => {
          setStreamingText(`Error: ${msg}`);
        },
      });
    } finally {
      setIsChatStreaming(false);
    }
  };

  const handleApplyWhatIf = (wf: WhatIfResult) => {
    if (!detail || !detail.report) return;
    setDetail({
      ...detail,
      project: {
        ...detail.project,
        category: wf.updated_inputs.category,
        location: wf.updated_inputs.location,
        platform: wf.updated_inputs.platform,
        budget_inr: wf.updated_inputs.budget_inr,
      },
      report: {
        ...detail.report,
        finance: wf.finance,
        analytics: wf.analytics || detail.report.analytics,
      },
    });
    setActiveNav("financials");
  };

  const handleToggleRoadmap = async (taskId: string, completed: boolean) => {
    if (!detail) return;
    setDetail({
      ...detail,
      roadmap_tasks: detail.roadmap_tasks.map((t) =>
        t.id === taskId ? { ...t, completed } : t
      ),
    });
    await toggleRoadmapTask(taskId, completed);
  };

  const handleExportMarkdown = () => {
    if (!detail?.report) return;
    const { project, report } = detail;
    const s = report.strategy;
    const f = report.finance;
    const md = [
      `# ${project.title} — BizPilot AI Launch Report`,
      `**Idea:** ${project.business_idea}`,
      `**Category:** ${project.category} | **Location:** ${project.location} | **Budget:** ₹${project.budget_inr.toLocaleString("en-IN")} | **Platform:** ${project.platform}`,
      `**Data Coverage Score:** ${report.analytics.data_coverage_score}/100 | **Provider:** ${report.provider_used}`,
      ``,
      `## Executive Summary`,
      s.executive_summary,
      ``,
      `## Financial Snapshot (Deterministic Python, Ex-GST)`,
      `- Customer Price: ₹${f.customer_price_inr} | Net Price (ex-GST): ₹${f.net_selling_price_inr} | Output GST: ₹${f.output_gst_per_unit_inr}`,
      `- Gross Margin: ${f.gross_margin_pct}% | Contribution After Acquisition: ₹${f.contribution_after_acquisition_inr}`,
      `- Break-Even Units: ${f.break_even_units_incl_acquisition ?? "N/A"}/mo | Base Year-1 Revenue (ex-GST): ₹${f.scenarios?.base?.year1_revenue_ex_gst_inr?.toLocaleString("en-IN")}`,
      ``,
      `## Market Research`,
      s.market_research,
      `## Competitor Analysis`,
      s.competitor_analysis,
      `## Target Customer Analysis`,
      s.target_customer_analysis,
      `## Financial Narrative`,
      s.financial_narrative,
      `## Marketing Strategy`,
      s.marketing_strategy,
      ``,
      `## Next Actions & Risks`,
      ...s.risks_and_next_actions.map((x) => `- ${x}`),
    ].join("\n");

    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${project.title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-bizpilot.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const report = detail?.report || null;
  const fin = report?.finance;
  const ana = report?.analytics;
  const strat = report?.strategy;

  const overviewKpis: KpiCardItem[] =
    fin && ana
      ? [
          {
            label: "Data Coverage",
            value: `${ana.data_coverage_score}/100`,
            delta: ana.modules?.competitors?.matched ? "Catalog Matched" : "Partial Match",
            tone: ana.data_coverage_score >= 80 ? "positive" : "neutral",
            tag: "Verified",
          },
          {
            label: "Net Price (ex-GST)",
            value: `₹${fin.net_selling_price_inr?.toLocaleString("en-IN")}`,
            delta: `${fin.gross_margin_pct}% gross`,
            tone: "positive",
            tag: fin.inputs_resolved?.price_source_tag === "external_benchmark" ? "Benchmark" : "Est.",
            bars: fin.scenarios?.base?.months?.map((m: any) => m.units_sold),
          },
          {
            label: "Break-Even Orders",
            value: fin.break_even_units_incl_acquisition !== null ? `${fin.break_even_units_incl_acquisition}/mo` : "N/A",
            delta: `Contrib ₹${fin.contribution_after_acquisition_inr}`,
            tone: fin.contribution_after_acquisition_inr > 0 ? "neutral" : "negative",
            tag: "Python Math",
            bars: fin.scenarios?.base?.months?.map((m: any) => m.revenue_ex_gst_inr),
          },
          {
            label: "Base Y1 Op. Profit",
            value: `₹${Math.round(fin.scenarios?.base?.year1_operating_profit_inr || 0).toLocaleString("en-IN")}`,
            delta: fin.break_even?.base_cash_investment_payback_month
              ? `Payback M${fin.break_even.base_cash_investment_payback_month}`
              : "No Y1 Payback",
            tone: (fin.scenarios?.base?.year1_operating_profit_inr || 0) >= 0 ? "positive" : "negative",
            tag: "Pre-Tax",
            bars: fin.scenarios?.base?.months?.map((m: any) => m.operating_profit_inr),
          },
        ]
      : [];

  return (
    <div className="min-h-screen bg-[#FAFAFA] text-neutral-900">
      <Sidebar
        activeNav={activeNav}
        onSelectNav={(nav) => {
          setActiveNav(nav);
          if (detail) setShowComposer(false);
        }}
        projects={projects}
        activeProjectId={detail?.project.id || null}
        onSelectProject={loadProject}
        onNewProject={() => setShowComposer(true)}
        onDeleteProject={handleDeleteProject}
        health={health}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      {/* Main Content Area */}
      <div className="lg:pl-64 flex flex-col min-h-screen">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 h-14 bg-white/90 backdrop-blur border-b border-neutral-200 px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg border border-neutral-200 text-neutral-700 hover:bg-neutral-50 cursor-pointer"
              aria-label="Open menu"
            >
              <Menu className="w-4 h-4" />
            </button>
            <h1 className="text-base sm:text-lg font-medium tracking-tight text-neutral-900 truncate">
              {showComposer || !detail ? "New Business Launch Plan" : detail.project.title}
            </h1>
            {!showComposer && report && (
              <span className="hidden sm:inline-flex items-center rounded-full border border-neutral-200 bg-neutral-50 px-2.5 py-0.5 text-[11px] font-medium text-neutral-600">
                {report.provider_used}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {!showComposer && report && (
              <button
                onClick={handleExportMarkdown}
                className="inline-flex items-center gap-1.5 rounded-xl border border-neutral-200 bg-white px-3 py-1.5 text-xs font-medium text-neutral-700 hover:bg-neutral-50 transition cursor-pointer"
              >
                <Download className="w-3.5 h-3.5" />
                Export
              </button>
            )}
            <button
              onClick={() => setShowComposer(true)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-neutral-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-neutral-800 transition cursor-pointer"
            >
              <Plus className="w-3.5 h-3.5" />
              New Plan
            </button>
          </div>
        </header>

        {/* Body */}
        <main className="flex-1 p-4 sm:p-6">
          {showComposer || !detail || !report ? (
            /* ---------------- COMPOSER VIEW ---------------- */
            <div className="max-w-3xl mx-auto py-6 sm:py-10 space-y-6">
              <div className="text-center space-y-2">
                <div className="inline-flex items-center gap-1.5 rounded-full border border-neutral-200 bg-white px-3 py-1 text-[11px] font-medium text-neutral-600">
                  <Sparkles className="w-3 h-3 text-neutral-900" />
                  Real Indian Datasets · Deterministic Python Math · RAG Citations
                </div>
                <h2 className="text-3xl sm:text-4xl font-medium tracking-tight text-neutral-900">
                  Turn a raw idea into a data-backed launch plan.
                </h2>
                <p className="text-sm text-neutral-500 max-w-xl mx-auto">
                  Enter your startup idea, budget, location, and channel. BizPilot AI runs market analytics,
                  ex-GST unit economics, and RAG retrieval before synthesizing your 90-day strategy.
                </p>
              </div>

              {/* Starter Chips */}
              <div className="flex flex-wrap justify-center gap-2">
                {STARTERS.map((st, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => {
                      setIdea(st.idea);
                      setCategory(st.category);
                      setLocation(st.location);
                      setBudget(st.budget_inr);
                      setAgeGroup(st.age_group);
                      setGender(st.gender);
                      setPlatform(st.platform);
                    }}
                    className="rounded-full border border-neutral-200 bg-white px-3.5 py-1.5 text-xs font-medium text-neutral-700 hover:border-neutral-900 hover:text-neutral-900 transition cursor-pointer"
                  >
                    {st.label}
                  </button>
                ))}
              </div>

              {/* Structured Intake Card */}
              <form
                onSubmit={handleLaunch}
                className="rounded-2xl border border-neutral-200 bg-white p-5 sm:p-6 space-y-4"
              >
                <div>
                  <label className="block text-xs font-medium text-neutral-700 mb-1.5">
                    Business Idea
                  </label>
                  <textarea
                    rows={3}
                    required
                    value={idea}
                    onChange={(e) => setIdea(e.target.value)}
                    placeholder="e.g., Launch a minimalist skincare serum brand in Delhi targeting women 18-25 on Instagram..."
                    className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3.5 py-2.5 text-sm text-neutral-900 focus:outline-none focus:border-neutral-900 focus:bg-white transition"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5 text-xs">
                  <div>
                    <label className="block font-medium text-neutral-600 mb-1">Category</label>
                    <input
                      type="text"
                      required
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 text-neutral-900 focus:outline-none focus:border-neutral-900 focus:bg-white"
                    />
                  </div>
                  <div>
                    <label className="block font-medium text-neutral-600 mb-1">Launch Location</label>
                    <input
                      type="text"
                      required
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                      className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 text-neutral-900 focus:outline-none focus:border-neutral-900 focus:bg-white"
                    />
                  </div>
                  <div>
                    <label className="block font-medium text-neutral-600 mb-1">Budget (₹ INR)</label>
                    <input
                      type="number"
                      min={1}
                      step="any"
                      required
                      value={budget || ""}
                      onChange={(e) => setBudget(e.target.value === "" ? 0 : Number(e.target.value))}
                      placeholder="Enter any amount (e.g. 222900)"
                      className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 text-neutral-900 tabular-nums focus:outline-none focus:border-neutral-900 focus:bg-white"
                    />
                  </div>
                  <div>
                    <label className="block font-medium text-neutral-600 mb-1">Target Age</label>
                    <select
                      value={ageGroup}
                      onChange={(e) => setAgeGroup(e.target.value)}
                      className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 text-neutral-900 focus:outline-none focus:border-neutral-900 focus:bg-white"
                    >
                      <option value="18-25">18–25</option>
                      <option value="26-35">26–35</option>
                      <option value="36-45">36–45</option>
                      <option value="46-55">46–55</option>
                      <option value="56+">56+</option>
                    </select>
                  </div>
                  <div>
                    <label className="block font-medium text-neutral-600 mb-1">Target Gender</label>
                    <select
                      value={gender}
                      onChange={(e) => setGender(e.target.value)}
                      className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 text-neutral-900 focus:outline-none focus:border-neutral-900 focus:bg-white"
                    >
                      <option value="All">All</option>
                      <option value="Female">Female</option>
                      <option value="Male">Male</option>
                    </select>
                  </div>
                  <div>
                    <label className="block font-medium text-neutral-600 mb-1">Selling Platform</label>
                    <select
                      value={platform}
                      onChange={(e) => setPlatform(e.target.value)}
                      className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 text-neutral-900 focus:outline-none focus:border-neutral-900 focus:bg-white"
                    >
                      <option value="Instagram">Instagram / D2C</option>
                      <option value="Amazon/Flipkart">Amazon / Flipkart</option>
                      <option value="Zomato/Swiggy">Zomato / Swiggy</option>
                      <option value="Offline">Offline Store / Stall</option>
                      <option value="Hybrid">Hybrid (Online + Offline)</option>
                    </select>
                  </div>
                  <div className="sm:col-span-2 lg:col-span-3">
                    <label className="block font-medium text-neutral-600 mb-1">Business Model Archetype</label>
                    <select
                      value={businessModel}
                      onChange={(e) => setBusinessModel(e.target.value)}
                      className="w-full rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2 text-neutral-900 focus:outline-none focus:border-neutral-900 focus:bg-white"
                    >
                      <option value="auto">Auto-Detect from Idea & Category</option>
                      <option value="physical_d2c">Physical Product / D2C / Retail (Inventory + Shipping)</option>
                      <option value="service_agency">Service / Agency / Consulting (Zero Inventory, Client Retainers)</option>
                      <option value="food_hospitality">Food / Cloud Kitchen / Cafe</option>
                      <option value="saas_digital">SaaS / App / Digital Product / Course</option>
                      <option value="local_service">Local Service / Clinic / Salon / Coaching (Bookings)</option>
                    </select>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-neutral-100">
                  <label className="inline-flex items-center gap-2 text-xs text-neutral-600 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={gstRegistered}
                      onChange={(e) => setGstRegistered(e.target.checked)}
                      className="accent-neutral-900"
                    />
                    GST Registered (separate Output GST from business revenue)
                  </label>

                  <button
                    type="submit"
                    disabled={isLaunching}
                    className="rounded-xl bg-neutral-900 px-5 py-2.5 text-xs font-medium text-white hover:bg-neutral-800 disabled:opacity-50 transition cursor-pointer"
                  >
                    {isLaunching ? "Generating Launch Strategy..." : "Generate Launch Strategy"}
                  </button>
                </div>
              </form>

              {/* Live SSE Progress Steps */}
              {launchSteps.length > 0 && (
                <div className="rounded-2xl border border-neutral-200 bg-white p-4 space-y-2">
                  <div className="text-xs font-semibold text-neutral-900">Pipeline Execution</div>
                  {launchSteps.map((s, idx) => (
                    <div key={idx} className="flex items-center gap-2 text-xs text-neutral-600">
                      <span className="h-1.5 w-1.5 rounded-full bg-neutral-900" />
                      <span>{s.label}</span>
                    </div>
                  ))}
                </div>
              )}

              {launchError && (
                <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-xs text-red-700">
                  {launchError}
                </div>
              )}
            </div>
          ) : (
            /* ---------------- TWO-PANE WORKSPACE ---------------- */
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
              {/* Left Pane: Claude-like Advisor Thread + What-If Chat */}
              <div className="lg:col-span-4 lg:sticky lg:top-20 lg:h-[calc(100vh-6.5rem)]">
                <ChatPane
                  title={detail.project.title}
                  messages={detail.chat_messages}
                  allCitations={report.citations}
                  streamingText={streamingText}
                  streamingWhatIf={streamingWhatIf}
                  isStreaming={isChatStreaming}
                  onSendMessage={handleSendChat}
                  onApplyWhatIf={handleApplyWhatIf}
                />
              </div>

              {/* Right Pane: Interactive Dashboard & Artifact */}
              <div className="lg:col-span-8 space-y-5">
                {/* Inline Tab Bar */}
                <div className="flex items-center gap-1.5 overflow-x-auto pb-1 no-print">
                  {(
                    [
                      ["overview", "Overview"],
                      ["financials", "Financials (Live)"],
                      ["market", "Market & ML"],
                      ["roadmap", "90-Day Roadmap"],
                      ["sources", "Sources & Models"],
                    ] as [ActiveNav, string][]
                  ).map(([id, label]) => (
                    <button
                      key={id}
                      onClick={() => setActiveNav(id)}
                      className={`shrink-0 rounded-xl px-3.5 py-1.5 text-xs font-medium transition cursor-pointer ${
                        activeNav === id
                          ? "bg-neutral-900 text-white"
                          : "bg-white border border-neutral-200 text-neutral-600 hover:text-neutral-900"
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                {activeNav === "overview" && strat && (
                  <div className="space-y-5">
                    <KpiRow cards={overviewKpis} />

                    <div className="rounded-2xl border border-neutral-200 bg-white p-5 space-y-2">
                      <div className="text-[11px] font-medium uppercase tracking-wider text-neutral-400">
                        Executive Summary
                      </div>
                      <p className="text-sm leading-relaxed text-neutral-800">{strat.executive_summary}</p>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {[
                        ["Market Research", strat.market_research],
                        ["Competitor Analysis", strat.competitor_analysis],
                        ["Target Customer Analysis", strat.target_customer_analysis],
                        ["Financial Narrative", strat.financial_narrative],
                        ["Marketing Strategy", strat.marketing_strategy],
                      ].map(([heading, body], idx) => (
                        <div key={idx} className="rounded-2xl border border-neutral-200 bg-white p-5 space-y-2">
                          <h3 className="text-sm font-semibold text-neutral-900">{heading}</h3>
                          <p className="text-xs leading-relaxed text-neutral-600 whitespace-pre-wrap">{body}</p>
                        </div>
                      ))}

                      <div className="rounded-2xl border border-neutral-200 bg-white p-5 space-y-2">
                        <h3 className="text-sm font-semibold text-neutral-900">Risks & Next Actions</h3>
                        <ul className="space-y-1.5 text-xs text-neutral-600">
                          {strat.risks_and_next_actions.map((item, i) => (
                            <li key={i} className="flex items-start gap-2">
                              <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-neutral-900 shrink-0" />
                              <span>{item}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                )}

                {activeNav === "financials" && fin && (
                  <FinancialSimulator
                    initialFinance={fin}
                    category={detail.project.category}
                    platform={detail.project.platform}
                    budgetInr={detail.project.budget_inr}
                    idea={detail.project.business_idea}
                  />
                )}

                {activeNav === "market" && ana && (
                  <MarketAndMLView analytics={ana} modelData={modelData} />
                )}

                {activeNav === "roadmap" && (
                  <RoadmapPanel
                    tasks={detail.roadmap_tasks}
                    onToggleTask={handleToggleRoadmap}
                  />
                )}

                {activeNav === "sources" && (
                  <SourcesPanel
                    citations={report.citations}
                    modelData={modelData}
                    dataQuality={dataQuality}
                  />
                )}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
