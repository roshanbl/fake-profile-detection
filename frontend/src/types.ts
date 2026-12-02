export type Classification = "GENUINE INDICATORS" | "SUSPICIOUS" | "INCONCLUSIVE";

export interface DetectionResult {
  analysis_id: string;
  platform: string;
  username: string;
  profile_url: string;
  classification: Classification;
  fraud_probability: number;
  model_confidence: number;
  model_version: string;
  image_phash: string;
  normalized_profile: Record<string, unknown>;
  module_scores: Record<string, Record<string, unknown>>;
  feature_importance: Record<string, number>;
  evidence: string[];
  unavailable_fields: string[];
  created_at: string;
}

export interface AnalysisJob {
  analysis_id: string;
  platform: string;
  username: string;
  status: "QUEUED" | "RUNNING" | "COMPLETED" | "CANCELLED" | "FAILED";
  current_stage: string;
  progress_pct: number;
  error_message?: string;
  is_benchmark: boolean;
  created_at: string;
}

export interface PlatformCapability {
  platform: string;
  display_name: string;
  supported_methods: string[];
  api_configured: boolean;
  live_data_available: boolean;
  notes: string;
  unsupported_fields: string[];
}

export interface DashboardSummary {
  total_analyses: number;
  classification_counts: Record<string, number>;
  by_platform: Record<string, number>;
  active_platforms: number;
  total_platforms: number;
  model_version: string;
  recent_jobs: AnalysisJob[];
}

export interface AuditLogItem {
  id: number;
  action: string;
  actor: string;
  target: string;
  outcome: string;
  details: string;
  created_at: string;
}
