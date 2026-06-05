"""Synthetic agentic-workflow trace generator.

Produces believable traces for an "enterprise sales summary" agent workflow
and injects realistic failure cascades. These stand in for traces that, in
production, Portkey's gateway/observability layer would emit.

Workflow shape:

    Planner Agent -> Retriever -> SQL Tool -> Summarizer (LLM)

Each scenario yields a `Trace`. The flagship scenario reproduces the canonical
cascade: provider latency spike -> retry storm -> context truncation ->
malformed tool call -> degraded final answer.
"""
from __future__ import annotations

import uuid

from .models import Span, SpanStatus, SpanType, Trace

QUERY = "Generate Q3 enterprise sales summary for the West region."

# Per-model pricing (USD per 1K tokens) used to compute span cost.
PRICING = {
    "gpt-4o": (0.005, 0.015),
    "gpt-4o-mini": (0.00015, 0.0006),
    "claude-3-5-sonnet": (0.003, 0.015),
    "gemini-1.5-flash": (0.000075, 0.0003),
    "text-embedding-3-large": (0.00013, 0.0),
}


def _cost(model: str, tin: int, tout: int) -> float:
    pin, pout = PRICING.get(model, (0.0, 0.0))
    return round((tin / 1000) * pin + (tout / 1000) * pout, 6)


class _Builder:
    """Sequentially appends spans, tracking wall-clock and a parent chain."""

    def __init__(self, name: str, query: str):
        self.trace_id = f"trc_{uuid.uuid4().hex[:10]}"
        self.name = name
        self.query = query
        self.clock = 0
        self.spans: list[Span] = []

    def add(
        self,
        *,
        name: str,
        type: SpanType,
        duration_ms: int,
        parent_id: str | None = None,
        status: SpanStatus = SpanStatus.ok,
        provider: str | None = None,
        model: str | None = None,
        tokens_in: int = 0,
        tokens_out: int = 0,
        retries: int = 0,
        error: str | None = None,
        attributes: dict | None = None,
        gap_ms: int = 40,
    ) -> Span:
        start = self.clock + gap_ms
        end = start + duration_ms
        self.clock = end
        span = Span(
            id=f"sp_{uuid.uuid4().hex[:8]}",
            parent_id=parent_id,
            name=name,
            type=type,
            status=status,
            start_ms=start,
            end_ms=end,
            duration_ms=duration_ms,
            provider=provider,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=_cost(model, tokens_in, tokens_out) if model else 0.0,
            retries=retries,
            error=error,
            attributes=attributes or {},
        )
        self.spans.append(span)
        return span

    def build(self, status: SpanStatus) -> Trace:
        return Trace(
            id=self.trace_id,
            name=self.name,
            query=self.query,
            status=status,
            started_at_ms=0,
            total_duration_ms=self.clock,
            total_cost_usd=round(sum(s.cost_usd for s in self.spans), 6),
            spans=self.spans,
        )


# --------------------------------------------------------------------------
# Healthy baseline
# --------------------------------------------------------------------------
def healthy_trace(name: str = "Sales Summary (healthy)") -> Trace:
    b = _Builder(name, QUERY)
    planner = b.add(
        name="Planner Agent", type=SpanType.agent, duration_ms=620,
        provider="openai", model="gpt-4o", tokens_in=900, tokens_out=180,
        attributes={"plan_steps": 3, "prompt_version": "v17"},
    )
    b.add(
        name="Retriever", type=SpanType.retrieval, duration_ms=310,
        parent_id=planner.id, provider="openai", model="text-embedding-3-large",
        tokens_in=400,
        attributes={"chunks": 6, "avg_relevance": 0.82, "poisoned_chunks": 0},
    )
    b.add(
        name="SQL Tool: revenue_by_region", type=SpanType.tool, duration_ms=140,
        parent_id=planner.id,
        attributes={"rows": 128, "valid_json": True},
    )
    b.add(
        name="Summarizer", type=SpanType.summarizer, duration_ms=900,
        parent_id=planner.id, provider="openai", model="gpt-4o",
        tokens_in=3200, tokens_out=420,
        attributes={
            "prompt_version": "v17", "context_window": 128000,
            "context_used": 3600, "hallucination_score": 0.04,
            "answer_quality": 0.93,
        },
    )
    return b.build(SpanStatus.ok)


# --------------------------------------------------------------------------
# Flagship: latency spike -> retry storm -> context truncation ->
#           malformed tool call -> degraded answer
# --------------------------------------------------------------------------
def latency_retry_cascade() -> Trace:
    b = _Builder("Sales Summary (incident)", QUERY)
    planner = b.add(
        name="Planner Agent", type=SpanType.agent, duration_ms=640,
        provider="openai", model="gpt-4o", tokens_in=900, tokens_out=180,
        attributes={"plan_steps": 3, "prompt_version": "v17"},
    )
    # 1) Provider latency spike on an LLM call.
    b.add(
        name="LLM Call (planner refine)", type=SpanType.llm, duration_ms=9200,
        parent_id=planner.id, status=SpanStatus.degraded,
        provider="openai", model="gpt-4o", tokens_in=1200, tokens_out=90,
        attributes={
            "latency_ms": 9200, "p99_baseline_ms": 1400,
            "latency_ratio": 6.6, "provider_status": "elevated",
        },
    )
    # 2) Retry storm triggered by the timeout.
    b.add(
        name="Retry: planner refine", type=SpanType.llm, duration_ms=8800,
        parent_id=planner.id, status=SpanStatus.error, retries=4,
        provider="openai", model="gpt-4o", tokens_in=4800, tokens_out=60,
        error="upstream timeout after 8000ms (attempt 4/4)",
        attributes={"retry_count": 4, "retry_window_ms": 36000},
    )
    # 3) Retries inflated the prompt; context window truncated.
    retr = b.add(
        name="Retriever", type=SpanType.retrieval, duration_ms=360,
        parent_id=planner.id, provider="openai",
        model="text-embedding-3-large", tokens_in=400,
        attributes={"chunks": 6, "avg_relevance": 0.79, "poisoned_chunks": 0},
    )
    # 4) Malformed tool call (truncated context corrupted the tool args).
    b.add(
        name="SQL Tool: revenue_by_region", type=SpanType.tool, duration_ms=80,
        parent_id=planner.id, status=SpanStatus.error,
        error="ToolValidationError: malformed JSON arguments (unterminated string)",
        attributes={
            "valid_json": False,
            "raw_args": '{"region":"West","quarter":"Q3,"metric":',
            "caused_by": "context_truncation",
        },
    )
    # 5) Degraded final answer.
    b.add(
        name="Summarizer", type=SpanType.summarizer, duration_ms=1500,
        parent_id=planner.id, status=SpanStatus.degraded,
        provider="openai", model="gpt-4o", tokens_in=130000, tokens_out=210,
        attributes={
            "prompt_version": "v17", "context_window": 128000,
            "context_used": 130000, "context_truncated": True,
            "hallucination_score": 0.61, "answer_quality": 0.42,
            "missing_tool_data": True,
        },
    )
    return b.build(SpanStatus.error)


# --------------------------------------------------------------------------
# Retrieval poisoning
# --------------------------------------------------------------------------
def retrieval_poisoning() -> Trace:
    b = _Builder("Sales Summary (retrieval poisoning)", QUERY)
    planner = b.add(
        name="Planner Agent", type=SpanType.agent, duration_ms=600,
        provider="openai", model="gpt-4o", tokens_in=900, tokens_out=170,
        attributes={"plan_steps": 3, "prompt_version": "v17"},
    )
    b.add(
        name="Retriever", type=SpanType.retrieval, duration_ms=520,
        parent_id=planner.id, status=SpanStatus.degraded, provider="openai",
        model="text-embedding-3-large", tokens_in=380,
        attributes={
            "chunks": 9, "avg_relevance": 0.31, "poisoned_chunks": 5,
            "relevance_baseline": 0.82, "index_version": "kb-2026-05-28",
        },
    )
    b.add(
        name="SQL Tool: revenue_by_region", type=SpanType.tool, duration_ms=150,
        parent_id=planner.id, attributes={"rows": 128, "valid_json": True},
    )
    b.add(
        name="Summarizer", type=SpanType.summarizer, duration_ms=1000,
        parent_id=planner.id, status=SpanStatus.degraded, provider="openai",
        model="gpt-4o", tokens_in=4200, tokens_out=540,
        attributes={
            "prompt_version": "v17", "context_window": 128000,
            "context_used": 4600, "hallucination_score": 0.58,
            "answer_quality": 0.49, "unsupported_claims": 7,
        },
    )
    return b.build(SpanStatus.degraded)


# --------------------------------------------------------------------------
# Prompt regression (v17 -> v18)
# --------------------------------------------------------------------------
def prompt_regression() -> Trace:
    b = _Builder("Sales Summary (prompt regression)", QUERY)
    planner = b.add(
        name="Planner Agent", type=SpanType.agent, duration_ms=610,
        provider="openai", model="gpt-4o", tokens_in=950, tokens_out=180,
        attributes={"plan_steps": 3, "prompt_version": "v18"},
    )
    b.add(
        name="Retriever", type=SpanType.retrieval, duration_ms=300,
        parent_id=planner.id, provider="openai",
        model="text-embedding-3-large", tokens_in=400,
        attributes={"chunks": 6, "avg_relevance": 0.81, "poisoned_chunks": 0},
    )
    b.add(
        name="SQL Tool: revenue_by_region", type=SpanType.tool, duration_ms=145,
        parent_id=planner.id, attributes={"rows": 128, "valid_json": True},
    )
    b.add(
        name="Summarizer", type=SpanType.summarizer, duration_ms=1700,
        parent_id=planner.id, status=SpanStatus.degraded, provider="openai",
        model="gpt-4o", tokens_in=3300, tokens_out=890,
        attributes={
            "prompt_version": "v18", "prev_prompt_version": "v17",
            "context_window": 128000, "context_used": 3700,
            "hallucination_score": 0.18, "hallucination_baseline": 0.04,
            "answer_quality": 0.71,
            "output_len_delta_pct": 22, "hallucination_delta_pct": 14,
            "cost_delta_pct": 19,
        },
    )
    return b.build(SpanStatus.degraded)


SCENARIO_BUILDERS = {
    "latency_retry_cascade": latency_retry_cascade,
    "retrieval_poisoning": retrieval_poisoning,
    "prompt_regression": prompt_regression,
    "healthy": healthy_trace,
}

SCENARIO_META = {
    "latency_retry_cascade": (
        "Latency → Retry Storm Cascade",
        "Provider latency spike triggers a retry storm that overflows the "
        "context window, corrupts a tool call, and degrades the final answer.",
    ),
    "retrieval_poisoning": (
        "Retrieval Poisoning",
        "A stale index injects irrelevant chunks, driving hallucinations and "
        "unsupported claims in the summary.",
    ),
    "prompt_regression": (
        "Prompt Regression (v17 → v18)",
        "A new prompt version degrades production quality: longer outputs, "
        "more hallucinations, higher cost.",
    ),
    "healthy": (
        "Healthy Baseline",
        "A clean, successful run used as the comparison baseline.",
    ),
}


def get_trace(scenario_id: str) -> Trace:
    builder = SCENARIO_BUILDERS.get(scenario_id)
    if builder is None:
        raise KeyError(scenario_id)
    return builder()
