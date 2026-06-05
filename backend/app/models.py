"""Core domain models for Portkey AutoOps.

A `Trace` is one execution of an agentic AI workflow. It is composed of
`Span`s (individual steps: agents, retrieval, tool calls, LLM calls, routing,
summarization). The Incident Copilot ingests a trace, reconstructs the
execution graph, attributes failures, and proposes/▶ executes recovery.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class SpanType(str, Enum):
    agent = "agent"
    retrieval = "retrieval"
    tool = "tool"
    llm = "llm"
    router = "router"
    summarizer = "summarizer"


class SpanStatus(str, Enum):
    ok = "ok"
    degraded = "degraded"
    error = "error"


class Severity(str, Enum):
    info = "info"
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Span(BaseModel):
    """A single step in an AI workflow execution."""

    id: str
    parent_id: Optional[str] = None
    name: str
    type: SpanType
    status: SpanStatus = SpanStatus.ok

    start_ms: int = 0
    end_ms: int = 0
    duration_ms: int = 0

    # LLM / provider metadata
    provider: Optional[str] = None
    model: Optional[str] = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0

    retries: int = 0
    error: Optional[str] = None

    # Free-form signals the analyzers inspect (relevance scores, prompt
    # version, context window usage, guardrail verdicts, etc.)
    attributes: dict[str, Any] = Field(default_factory=dict)


class Trace(BaseModel):
    """A full agentic workflow execution."""

    id: str
    name: str
    query: str
    status: SpanStatus = SpanStatus.ok
    started_at_ms: int = 0
    total_duration_ms: int = 0
    total_cost_usd: float = 0.0
    spans: list[Span] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    label: str
    type: SpanType
    status: SpanStatus
    duration_ms: int
    cost_usd: float
    provider: Optional[str] = None
    model: Optional[str] = None
    attributes: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    source: str
    target: str
    # "flow" = normal execution edge, "causal" = inferred failure propagation
    kind: str = "flow"
    label: Optional[str] = None


class ExecutionGraph(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)


class Finding(BaseModel):
    """One observation from an analyzer agent."""

    agent: str
    category: str
    title: str
    severity: Severity
    confidence: float
    span_ids: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)


class CausalLink(BaseModel):
    """An ordered cause -> effect step in the reconstructed failure chain."""

    cause: str
    effect: str
    detail: Optional[str] = None
    span_ids: list[str] = Field(default_factory=list)


class RecoveryAction(BaseModel):
    action: str
    description: str
    target: Optional[str] = None
    applied: bool = False


class RootCause(BaseModel):
    root_cause: str
    category: str
    confidence: float
    summary: str
    evidence: list[str] = Field(default_factory=list)
    # Principal (linear) cause -> effect path used for the narrative/report.
    causal_chain: list[CausalLink] = Field(default_factory=list)
    # Full branching set of inferred causal links, overlaid on the graph.
    all_causal_links: list[CausalLink] = Field(default_factory=list)


class Incident(BaseModel):
    """The full Incident Copilot result for a single workflow run."""

    id: str
    scenario_id: str
    title: str
    status: str  # "failed", "degraded", "recovered", "healthy"
    trace: Trace
    graph: ExecutionGraph
    findings: list[Finding] = Field(default_factory=list)
    root_cause: Optional[RootCause] = None
    recovery_actions: list[RecoveryAction] = Field(default_factory=list)
    recovered_trace: Optional[Trace] = None
    report_markdown: str = ""
    llm_enriched: bool = False


class ScenarioInfo(BaseModel):
    id: str
    name: str
    description: str
    query: str
