"""Autonomous recovery layer.

Maps a diagnosed root cause to concrete recovery actions that map directly onto
Portkey's gateway primitives (provider routing, fallback, retry policy, context
controls, prompt rollback, tool guards). Then synthesizes a "recovered" trace
that demonstrates a successful re-run after the actions are applied.
"""
from __future__ import annotations

import datetime as _dt

from .models import (
    Incident,
    RecoveryAction,
    RootCause,
    SpanStatus,
    Trace,
)
from .simulator import healthy_trace

# Recovery playbooks keyed by root-cause category.
PLAYBOOKS: dict[str, list[RecoveryAction]] = {
    "latency_spike": [
        RecoveryAction(
            action="reroute_provider",
            description="Route traffic away from the degraded provider to a healthy fallback.",
            target="openai/gpt-4o → gemini-1.5-flash",
        ),
        RecoveryAction(
            action="tighten_retry_policy",
            description="Cap retries and shorten timeout to prevent a retry storm.",
            target="max_retries 4 → 1, timeout 8000ms → 2500ms",
        ),
        RecoveryAction(
            action="reduce_context",
            description="Trim accumulated context so the request stays within the window.",
            target="summarizer context 130k → 32k tokens",
        ),
        RecoveryAction(
            action="retry_tool_call",
            description="Re-issue the tool call with validated, schema-checked arguments.",
            target="SQL Tool: revenue_by_region",
        ),
    ],
    "retrieval_poisoning": [
        RecoveryAction(
            action="rerun_retrieval",
            description="Re-run retrieval against the last-known-good index with a higher relevance threshold.",
            target="index kb-2026-05-28 → kb-2026-05-21 (pinned)",
        ),
        RecoveryAction(
            action="rerank_and_filter",
            description="Apply a cross-encoder re-rank and drop chunks below the relevance floor.",
            target="min_relevance 0.0 → 0.6",
        ),
        RecoveryAction(
            action="enable_grounding_guardrail",
            description="Require citations; block unsupported claims at the gateway.",
            target="guardrail: grounded-citations",
        ),
    ],
    "prompt_regression": [
        RecoveryAction(
            action="rollback_prompt",
            description="Roll the prompt back to the last version that met quality SLOs.",
            target="prompt v18 → v17",
        ),
        RecoveryAction(
            action="canary_new_prompt",
            description="Re-introduce the new prompt behind a 5% canary with quality gates.",
            target="v18 @ 5% traffic",
        ),
    ],
    "tool_failure": [
        RecoveryAction(
            action="repair_tool_args",
            description="Regenerate tool arguments under strict JSON-schema validation.",
            target="SQL Tool: revenue_by_region",
        ),
        RecoveryAction(
            action="reduce_context",
            description="Reduce context so tool arguments are not truncated.",
            target="context 130k → 32k tokens",
        ),
    ],
    "retry_storm": [
        RecoveryAction(
            action="tighten_retry_policy",
            description="Apply exponential backoff with a hard retry cap.",
            target="max_retries 4 → 1",
        ),
        RecoveryAction(
            action="reroute_provider",
            description="Fail over to a healthy provider after the first timeout.",
            target="openai/gpt-4o → claude-3-5-sonnet",
        ),
    ],
}

_DEFAULT_ACTIONS = [
    RecoveryAction(
        action="reroute_provider",
        description="Fail over to a healthy provider/model.",
        target="primary → fallback",
    ),
    RecoveryAction(
        action="reduce_context",
        description="Reduce context size to stabilize generation.",
    ),
]


def plan_recovery(root_cause: RootCause | None) -> list[RecoveryAction]:
    if root_cause is None:
        return []
    return [a.model_copy() for a in PLAYBOOKS.get(root_cause.category, _DEFAULT_ACTIONS)]


def apply_recovery(actions: list[RecoveryAction]) -> Trace:
    """Simulate re-execution after recovery — a clean, healthy run."""
    for a in actions:
        a.applied = True
    recovered = healthy_trace(name="Sales Summary (recovered)")
    # Reflect that recovery used a fallback provider where relevant.
    for s in recovered.spans:
        if s.type.value in ("llm", "summarizer", "agent") and s.provider == "openai":
            s.attributes["recovery_note"] = "served via gateway recovery policy"
    return recovered


def build_report(incident: Incident) -> str:
    rc = incident.root_cause
    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = []
    lines.append(f"# Incident Report — {incident.title}")
    lines.append("")
    lines.append(f"- **Incident ID:** `{incident.id}`")
    lines.append(f"- **Status:** {incident.status.upper()}")
    lines.append(f"- **Detected:** {now}")
    lines.append(f"- **Workflow:** {incident.trace.name}")
    lines.append(f"- **Query:** {incident.trace.query}")
    lines.append(
        f"- **Trace cost / duration:** ${incident.trace.total_cost_usd:.4f} "
        f"/ {incident.trace.total_duration_ms:,}ms"
    )
    lines.append("")

    if rc:
        lines.append("## Root Cause")
        lines.append(f"**{rc.root_cause}** (confidence {rc.confidence:.0%})")
        lines.append("")
        lines.append(rc.summary)
        lines.append("")
        if rc.causal_chain:
            lines.append("### Causal Chain")
            chain_nodes = [rc.causal_chain[0].cause] + [c.effect for c in rc.causal_chain]
            lines.append(" → ".join(chain_nodes))
            lines.append("")
            for link in rc.causal_chain:
                lines.append(f"- **{link.cause} → {link.effect}** — {link.detail}")
            lines.append("")
        if rc.evidence:
            lines.append("### Evidence")
            for e in rc.evidence:
                lines.append(f"- {e}")
            lines.append("")

    if incident.findings:
        lines.append("## Agent Findings")
        for f in incident.findings:
            lines.append(f"- `{f.agent}` — **{f.title}** ({f.severity.value}, {f.confidence:.0%})")
        lines.append("")

    if incident.recovery_actions:
        lines.append("## Recovery Actions")
        for a in incident.recovery_actions:
            mark = "✓" if a.applied else "•"
            tgt = f" — {a.target}" if a.target else ""
            lines.append(f"- {mark} **{a.action}**: {a.description}{tgt}")
        lines.append("")

    if incident.recovered_trace:
        rt = incident.recovered_trace
        lines.append("## Outcome")
        lines.append(
            f"Re-run after recovery completed **{rt.status.value}** in "
            f"{rt.total_duration_ms:,}ms at ${rt.total_cost_usd:.4f}."
        )
        lines.append("")

    return "\n".join(lines)
