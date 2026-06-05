import type { Severity, SpanStatus } from "./types";

export const STATUS_COLORS: Record<SpanStatus, { bg: string; border: string; text: string; dot: string }> = {
  ok: { bg: "rgba(34,197,94,0.10)", border: "#22c55e", text: "#86efac", dot: "#22c55e" },
  degraded: { bg: "rgba(234,179,8,0.10)", border: "#eab308", text: "#fde68a", dot: "#eab308" },
  error: { bg: "rgba(239,68,68,0.12)", border: "#ef4444", text: "#fca5a5", dot: "#ef4444" },
};

export const SEVERITY_COLORS: Record<Severity, string> = {
  info: "#64748b",
  low: "#38bdf8",
  medium: "#eab308",
  high: "#f97316",
  critical: "#ef4444",
};

export const TYPE_ICON: Record<string, string> = {
  agent: "◆",
  retrieval: "⌕",
  tool: "⚙",
  llm: "✦",
  router: "⇄",
  summarizer: "▤",
};

export const TYPE_LANE: Record<string, number> = {
  agent: 0,
  llm: 1,
  retrieval: 2,
  tool: 3,
  summarizer: 1,
  router: 2,
};

export function fmtMs(ms: number): string {
  if (ms >= 1000) return `${(ms / 1000).toFixed(2)}s`;
  return `${ms}ms`;
}

export function fmtUsd(v: number): string {
  return `$${v.toFixed(v < 0.01 ? 5 : 4)}`;
}
