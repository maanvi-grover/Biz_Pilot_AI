import type { HealthStatus, ProjectDetail, ProjectSummary, WhatIfResult, Citation } from "../types";

const _envUrl = (import.meta.env.VITE_API_URL || "").trim().replace(/\/+$/, "");
const BASE = _envUrl ? (_envUrl.endsWith("/api") ? _envUrl : `${_envUrl}/api`) : "/api";

async function jsonFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

export async function getHealth(): Promise<HealthStatus> {
  return jsonFetch<HealthStatus>("/health");
}

export async function listProjects(): Promise<ProjectSummary[]> {
  const res = await jsonFetch<{ projects: ProjectSummary[] }>("/projects");
  return res.projects;
}

export async function getProject(projectId: string): Promise<ProjectDetail> {
  return jsonFetch<ProjectDetail>(`/projects/${projectId}`);
}

export async function deleteProject(projectId: string): Promise<void> {
  await jsonFetch(`/projects/${projectId}`, { method: "DELETE" });
}

export async function toggleRoadmapTask(taskId: string, completed: boolean) {
  return jsonFetch<{ task: any }>(`/roadmap/${taskId}`, {
    method: "PATCH",
    body: JSON.stringify({ completed }),
  });
}

export async function simulateFinance(payload: Record<string, any>) {
  return jsonFetch<any>("/finance/simulate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getModelMetrics() {
  return jsonFetch<{ metrics: any; forecasts: any; pincode_clusters: any[] }>("/models/metrics");
}

export async function predictCosmeticPrice(payload: {
  category: string;
  subcategory: string;
  website: string;
  form: string;
  rating: number;
  review_count: number;
  has_ingredients: boolean;
}) {
  return jsonFetch<{
    predicted_price_inr: number;
    typical_band_inr: [number, number];
    model_winner: string;
    data_scope: string;
    note: string;
  }>("/models/predict-price", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function getDataQuality() {
  return jsonFetch<Record<string, any>>("/data/quality");
}

async function consumeSSE(
  res: Response,
  onEvent: (event: string, data: any) => void
) {
  if (!res.ok || !res.body) {
    throw new Error(`Stream failed (HTTP ${res.status})`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";

    for (const block of chunks) {
      if (!block.trim()) continue;
      let eventName = "message";
      let dataStr = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataStr += line.slice(5).trim();
        }
      }
      if (dataStr) {
        onEvent(eventName, JSON.parse(dataStr));
      }
    }
  }
}

export async function launchStream(
  payload: Record<string, any>,
  handlers: {
    onStep: (step: { step: string; label: string }) => void;
    onComplete: (result: { project_id: string; provider_used: string; detail: ProjectDetail }) => void;
    onError: (msg: string) => void;
  }
) {
  const res = await fetch(`${BASE}/launch/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  await consumeSSE(res, (ev, data) => {
    if (ev === "step") handlers.onStep(data);
    else if (ev === "complete") handlers.onComplete(data);
    else if (ev === "error") handlers.onError(data.detail || "Launch error");
  });
}

export async function chatStream(
  projectId: string,
  question: string,
  handlers: {
    onWhatIf?: (whatIf: WhatIfResult) => void;
    onCitations?: (citations: Citation[]) => void;
    onMeta?: (provider: string) => void;
    onToken: (token: string) => void;
    onDone: (payload: { message: any; provider: string }) => void;
    onError: (msg: string) => void;
  }
) {
  const res = await fetch(`${BASE}/projects/${projectId}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  await consumeSSE(res, (ev, data) => {
    if (ev === "what_if" && handlers.onWhatIf) handlers.onWhatIf(data);
    else if (ev === "citations" && handlers.onCitations) handlers.onCitations(data.citations || []);
    else if (ev === "meta" && handlers.onMeta) handlers.onMeta(data.provider || "");
    else if (ev === "token") handlers.onToken(data.text || "");
    else if (ev === "done") handlers.onDone(data);
    else if (ev === "error") handlers.onError(data.detail || "Chat error");
  });
}
