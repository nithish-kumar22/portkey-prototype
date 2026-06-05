"""Root-cause engine.

Aggregates findings from the analyzer agents into a single ranked root cause
plus an ordered causal chain (cause -> effect -> ... -> impact). The causal
ordering is driven by a small, explicit knowledge base of how LLM-system
failure modes propagate, so the reconstructed chain reads like an incident
narrative rather than a flat list of alerts.
"""
from __future__ import annotations

from .models import CausalLink, Finding, RootCause, Severity, Trace

# How one failure category propagates to the next. Edges are (cause, effect).
CAUSAL_RULES: list[tuple[str, str, str]] = [
    ("latency_spike", "retry_storm", "timeout triggered automatic retries"),
    ("retry_storm", "context_overflow", "accumulated retry prompts overflowed the context window"),
    ("retry_storm", "token_inflation", "repeated attempts inflated token spend"),
    ("context_overflow", "tool_failure", "truncated context corrupted the tool-call arguments"),
    ("context_overflow", "hallucination", "dropped context forced the model to guess"),
    ("tool_failure", "hallucination", "missing tool data was hallucinated"),
    ("retrieval_poisoning", "hallucination", "irrelevant chunks were treated as ground truth"),
    ("prompt_regression", "hallucination", "new prompt loosened grounding constraints"),
    ("prompt_regression", "cost_spike", "new prompt produced longer, costlier responses"),
    ("span_error", "hallucination", "failed step left a gap the model filled in"),
]

# Human-readable labels per category, used for the root-cause headline.
CATEGORY_LABELS = {
    "latency_spike": "Provider latency spike",
    "retry_storm": "Retry storm",
    "context_overflow": "Context window overflow",
    "tool_failure": "Malformed tool call",
    "hallucination": "Model hallucination",
    "retrieval_poisoning": "Retrieval poisoning",
    "prompt_regression": "Prompt regression",
    "cost_spike": "Cost spike",
    "token_inflation": "Token inflation",
    "span_error": "Step failure",
}

_SEVERITY_WEIGHT = {
    Severity.info: 0.2,
    Severity.low: 0.4,
    Severity.medium: 0.7,
    Severity.high: 1.0,
    Severity.critical: 1.2,
}


def _earliest_span_start(trace: Trace, span_ids: list[str]) -> int:
    starts = [s.start_ms for s in trace.spans if s.id in span_ids]
    return min(starts) if starts else 10**9


def diagnose(trace: Trace, findings: list[Finding]) -> RootCause | None:
    if not findings:
        return None

    present = {f.category for f in findings}
    # Strongest finding per category (used for confidence + evidence).
    best: dict[str, Finding] = {}
    for f in findings:
        cur = best.get(f.category)
        score = f.confidence * _SEVERITY_WEIGHT[f.severity]
        if cur is None or score > cur.confidence * _SEVERITY_WEIGHT[cur.severity]:
            best[f.category] = f

    # Build the causal subgraph restricted to categories we actually observed.
    active_edges = [(c, e, d) for (c, e, d) in CAUSAL_RULES if c in present and e in present]
    has_incoming = {e for (_, e, _) in active_edges}

    # Root candidates: present categories with no incoming causal edge.
    roots = [c for c in present if c not in has_incoming]
    if not roots:
        roots = list(present)

    # Rank roots by (severity*confidence, then earliest occurrence in the trace).
    def root_key(cat: str):
        f = best[cat]
        return (
            f.confidence * _SEVERITY_WEIGHT[f.severity],
            -_earliest_span_start(trace, f.span_ids),
        )

    root = max(roots, key=root_key)
    root_finding = best[root]

    def make_link(c: str, e: str, detail: str) -> CausalLink:
        return CausalLink(
            cause=CATEGORY_LABELS.get(c, c),
            effect=CATEGORY_LABELS.get(e, e),
            detail=detail,
            span_ids=(best[c].span_ids[:1] + best[e].span_ids[:1]),
        )

    # Full branching set of causal links (drives the graph overlay).
    all_links = [make_link(c, e, d) for (c, e, d) in active_edges]

    # Principal linear path: the longest cause->effect chain from the root.
    adj: dict[str, list[tuple[str, str]]] = {}
    for (c, e, d) in active_edges:
        adj.setdefault(c, []).append((e, d))

    best_path: list[tuple[str, str, str]] = []

    def longest(cat: str, acc: list[tuple[str, str, str]], seen: set[str]):
        nonlocal best_path
        if len(acc) > len(best_path):
            best_path = list(acc)
        for (e, d) in adj.get(cat, []):
            if e in seen:
                continue
            longest(e, acc + [(cat, e, d)], seen | {e})

    longest(root, [], {root})
    chain = [make_link(c, e, d) for (c, e, d) in best_path]

    # Confidence: anchored on the root finding, nudged up when a coherent
    # multi-step chain corroborates it.
    confidence = root_finding.confidence
    if chain:
        confidence = min(0.97, confidence + 0.03 * len(chain))

    evidence: list[str] = list(root_finding.evidence)
    # Add the terminal impact's evidence (the observable degradation).
    impacts = [c.effect for c in chain]
    if impacts:
        terminal_cat = next(
            (cat for cat, lab in CATEGORY_LABELS.items() if lab == impacts[-1]),
            None,
        )
        if terminal_cat and terminal_cat in best:
            evidence += [e for e in best[terminal_cat].evidence if e not in evidence][:2]

    label = CATEGORY_LABELS.get(root, root)
    if chain:
        summary = (
            f"{label} is the root trigger. It propagated through "
            + " → ".join([chain[0].cause] + [c.effect for c in chain])
            + ", culminating in a degraded final answer."
        )
    else:
        summary = f"{label} is the most likely root cause of the degradation."

    return RootCause(
        root_cause=label,
        category=root,
        confidence=round(confidence, 2),
        summary=summary,
        evidence=evidence,
        causal_chain=chain,
        all_causal_links=all_links,
    )
