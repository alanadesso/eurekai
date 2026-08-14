export type RunStatus =
  | "pending"
  | "clarifying"
  | "awaiting_input"
  | "researching"
  | "synthesizing"
  | "completed"
  | "partial"
  | "failed";

export type DimensionStatus = "pending" | "running" | "completed" | "failed" | "timeout";

export type DimensionKey =
  | "feasibility"
  | "competitors"
  | "market_state"
  | "technical_challenges"
  | "revenue_potential"
  | "business_model";

export interface DimensionResult {
  dimension: DimensionKey;
  status: DimensionStatus;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface DimensionDetail extends DimensionResult {
  content_md: string | null;
}

export interface RunSummary {
  id: string;
  idea: string;
  status: RunStatus;
  is_demo: boolean;
  created_at: string;
  completed_at: string | null;
}

export interface RunDetail extends RunSummary {
  error: string | null;
  brief_md: string | null;
  questions: string[];
  answers: string[] | null;
  report_md: string | null;
  research_model: string;
  synthesis_model: string;
  research_minutes: number;
  report_pages: number;
  total_cost_usd: number | null;
  dimensions: DimensionResult[];
}

export interface AppConfig {
  available_models: string[];
  default_research_model: string;
  default_synthesis_model: string;
  default_research_minutes: number;
  min_research_minutes: number;
  max_research_minutes: number;
  default_report_pages: number;
  min_report_pages: number;
  max_report_pages: number;
  est_tokens_per_agent_minute: number;
  est_synthesis_tokens: number;
  dimension_count: number;
}

export const TERMINAL_STATUSES: RunStatus[] = ["completed", "partial", "failed"];

export const DIMENSION_LABELS: Record<DimensionKey, string> = {
  feasibility: "Feasibility",
  competitors: "Competitors",
  market_state: "Market & State of the Art",
  technical_challenges: "Technical Challenges",
  revenue_potential: "Revenue Potential",
  business_model: "Business Model",
};
