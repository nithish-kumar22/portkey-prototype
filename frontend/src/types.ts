export type SpanStatus = "ok" | "degraded" | "error";
export type Severity = "info" | "low" | "medium" | "high" | "critical";

export interface Span {
  id: string;
  parent_id: string | null;
  name: string;
  type: string;
  status: SpanStatus;
  start_ms: number;
  end_ms: number;
  duration_ms: number;
  provider?: string | null;
  model?: string | null;
  tokens_in: number;
  tokens_out: number;
  cost_usd: number;
  retries: number;
  error?: string | null;
  attributes: Record<string, unknown>;
}

export interface Trace {
  id: string;
  name: string;
  query: string;
  status: SpanStatus;
  started_at_ms: number;
  total_duration_ms: number;
  total_cost_usd: number;
  spans: Span[];
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  status: SpanStatus;
  duration_ms: number;
  cost_usd: number;
  provider?: string | null;
  model?: string | null;
  attributes: Record<string, unknown>;
}

export interface GraphEdge {
  source: string;
  target: string;
  kind: "flow" | "causal";
  label?: string | null;
}

export interface ExecutionGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface Finding {
  agent: string;
  category: string;
  title: string;
  severity: Severity;
  confidence: number;
  span_ids: string[];
  evidence: string[];
}

export interface CausalLink {
  cause: string;
  effect: string;
  detail?: string | null;
  span_ids: string[];
}

export interface RecoveryAction {
  action: string;
  description: string;
  target?: string | null;
  applied: boolean;
}

export interface RootCause {
  root_cause: string;
  category: string;
  confidence: number;
  summary: string;
  evidence: string[];
  causal_chain: CausalLink[];
  all_causal_links: CausalLink[];
}

export interface Incident {
  id: string;
  scenario_id: string;
  title: string;
  status: string;
  trace: Trace;
  graph: ExecutionGraph;
  findings: Finding[];
  root_cause: RootCause | null;
  recovery_actions: RecoveryAction[];
  recovered_trace: Trace | null;
  report_markdown: string;
  llm_enriched: boolean;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  description: string;
  query: string;
}

export interface AgentInfo {
  name: string;
  responsibility: string;
}
