import type {
  AnalysisJob,
  AuditLogItem,
  DashboardSummary,
  DetectionResult,
  PlatformCapability,
} from "./types";

const API_BASE = import.meta.env.VITE_API_URL || "";

export function getWsUrl(analysisId: string): string {
  if (import.meta.env.VITE_WS_URL) return `${import.meta.env.VITE_WS_URL}/ws/analysis/${analysisId}`;
  if (import.meta.env.DEV) return `ws://127.0.0.1:8000/ws/analysis/${analysisId}`;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws/analysis/${analysisId}`;
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const j = await res.json();
      msg = j.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return (await res.json()) as T;
}

export const api = {
  dashboard: () => req<DashboardSummary>("/api/dashboard"),
  analyze: (target: string, platform?: string) =>
    req<{ analysis_id: string; platform: string; username: string; status: string }>("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target, platform: platform || null }),
    }),
  analyzeBenchmark: (scenario: "genuine" | "suspicious") =>
    req<{ analysis_id: string; scenario: string; status: string; is_benchmark: boolean }>(
      "/api/analyze/benchmark",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario }),
      }
    ),
  cancelJob: (analysisId: string) =>
    req(`/api/analyze/${encodeURIComponent(analysisId)}/cancel`, { method: "POST" }),
  getJob: (analysisId: string) => req<AnalysisJob>(`/api/jobs/${encodeURIComponent(analysisId)}`),
  results: (platform = "ALL", classification = "ALL") => {
    const q = new URLSearchParams();
    if (platform !== "ALL") q.set("platform", platform);
    if (classification !== "ALL") q.set("classification", classification);
    return req<DetectionResult[]>(`/api/results?${q.toString()}`);
  },
  getResult: (analysisId: string) =>
    req<DetectionResult>(`/api/results/${encodeURIComponent(analysisId)}`),
  exportDossierUrl: (analysisId: string) =>
    `${API_BASE}/api/results/${encodeURIComponent(analysisId)}/export.json`,
  purgeHistory: (days?: number) =>
    req(`/api/history/purge${days !== undefined ? `?days=${days}` : ""}`, { method: "DELETE" }),
  modelPerformance: () => req<{ active_model: Record<string, unknown>; versions: Record<string, unknown>[] }>("/api/model/performance"),
  platforms: () => req<PlatformCapability[]>("/api/platforms"),
  settings: () => req<Record<string, string>>("/api/settings"),
  updateSettings: (payload: Record<string, unknown>) =>
    req<Record<string, string>>("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  auditLogs: () => req<AuditLogItem[]>("/api/audit-logs"),
};
