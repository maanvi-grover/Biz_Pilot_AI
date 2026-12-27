export interface ProjectSummary {
  id: string;
  title: string;
  business_idea: string;
  category: string;
  location: string;
  budget_inr: number;
  target_audience: string;
  gender: string;
  platform: string;
  created_at: string;
  updated_at: string;
  has_report: boolean;
}

export interface Citation {
  citation_id: string;
  doc_id: string;
  text: string;
  domain: string;
  country: string;
  data_scope: string;
  scope_badge: string;
  source_file: string;
  category: string;
  data_type: string;
  similarity_score: number;
}

export interface RoadmapPhase {
  week_range: string;
  phase: string;
  tasks: string[];
}

export interface Strategy {
  executive_summary: string;
  market_research: string;
  competitor_analysis: string;
  target_customer_analysis: string;
  financial_narrative: string;
  marketing_strategy: string;
  roadmap_90_days: RoadmapPhase[];
  risks_and_next_actions: string[];
}

export interface RoadmapTask {
  id: string;
  project_id: string;
  week_label: string;
  phase: string;
  task_title: string;
  owner: string;
  completed: boolean;
  sort_order: number;
}

export interface WhatIfResult {
  detected_changes: string[];
  overrides: Record<string, any>;
  updated_inputs: {
    category: string;
    location: string;
    platform: string;
    budget_inr: number;
  };
  comparison: {
    original: Record<string, any>;
    what_if: Record<string, any>;
  };
  finance: any;
  analytics: any | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations: Citation[];
  created_at: string;
  what_if?: WhatIfResult | null;
}

export interface ReportData {
  id: string;
  version: number;
  provider_used: string;
  created_at: string;
  analytics: any;
  finance: any;
  strategy: Strategy;
  citations: Citation[];
}

export interface ProjectDetail {
  project: ProjectSummary;
  report: ReportData | null;
  chat_messages: ChatMessage[];
  roadmap_tasks: RoadmapTask[];
}

export interface HealthStatus {
  status: string;
  database_ready: boolean;
  chroma_ready: boolean;
  ml_models_ready: boolean;
  llm: {
    gemini_configured: boolean;
    gemini_model: string;
    ollama_reachable: boolean;
    ollama_model: string;
  };
}

export type ActiveNav = "overview" | "financials" | "market" | "roadmap" | "sources";
export type ScenarioKey = "conservative" | "base" | "optimistic";
