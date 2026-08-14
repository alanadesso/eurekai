import type { AppConfig, DimensionDetail, RunDetail, RunSummary } from "./types";

const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new Error(detail?.detail ?? `${res.status} ${res.statusText}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface CreateRunOptions {
  research_minutes?: number;
  report_pages?: number;
  research_model?: string;
  synthesis_model?: string;
}

export const api = {
  getConfig: () => request<AppConfig>("/api/config"),
  createRun: (idea: string, options?: CreateRunOptions) =>
    request<RunSummary>("/api/runs", {
      method: "POST",
      body: JSON.stringify({ idea, ...options }),
    }),
  listRuns: () => request<RunSummary[]>("/api/runs"),
  getRun: (id: string) => request<RunDetail>(`/api/runs/${id}`),
  getDimension: (id: string, dimension: string) =>
    request<DimensionDetail>(`/api/runs/${id}/dimensions/${dimension}`),
  startResearch: (id: string, answers: string[]) =>
    request<RunDetail>(`/api/runs/${id}/start`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    }),
  retryDimension: (id: string, dimension: string) =>
    request<RunDetail>(`/api/runs/${id}/dimensions/${dimension}/retry`, { method: "POST" }),
  deleteRun: (id: string) => request<void>(`/api/runs/${id}`, { method: "DELETE" }),
  seedDemo: () => request<RunSummary>("/api/seed/demo", { method: "POST" }),
  reportUrl: (id: string) => `${BASE}/api/runs/${id}/report.md`,
  researchUrl: (id: string) => `${BASE}/api/runs/${id}/research.md`,
  getResearchText: async (id: string): Promise<string> => {
    const res = await fetch(`${BASE}/api/runs/${id}/research.md`);
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
    return res.text();
  },
};
