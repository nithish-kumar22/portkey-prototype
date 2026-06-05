from __future__ import annotations

from ..models import Finding, Severity, SpanStatus, SpanType, Trace
from .base import Analyzer


class TraceAgent(Analyzer):
    """Reconstructs flow health: latency spikes, retry storms, timeouts."""

    name = "Trace Agent"
    responsibility = "Reconstruct flow; detect latency spikes & retry storms"

    def analyze(self, trace: Trace) -> list[Finding]:
        findings: list[Finding] = []

        for s in trace.spans:
            ratio = s.attributes.get("latency_ratio")
            if ratio and ratio >= 3:
                findings.append(
                    Finding(
                        agent=self.name,
                        category="latency_spike",
                        title=f"Provider latency spike on {s.name}",
                        severity=Severity.high,
                        confidence=min(0.95, 0.6 + 0.05 * ratio),
                        span_ids=[s.id],
                        evidence=[
                            f"{s.provider}/{s.model} latency {s.attributes.get('latency_ms')}ms "
                            f"vs p99 baseline {s.attributes.get('p99_baseline_ms')}ms "
                            f"({ratio:.1f}x)",
                            f"provider status reported '{s.attributes.get('provider_status', 'unknown')}'",
                        ],
                    )
                )

        total_retries = sum(s.retries for s in trace.spans)
        if total_retries >= 3:
            retry_spans = [s for s in trace.spans if s.retries > 0]
            findings.append(
                Finding(
                    agent=self.name,
                    category="retry_storm",
                    title=f"Retry storm: {total_retries} retries across {len(retry_spans)} span(s)",
                    severity=Severity.high,
                    confidence=0.88,
                    span_ids=[s.id for s in retry_spans],
                    evidence=[
                        f"{s.name}: {s.retries} retries"
                        + (f" — {s.error}" if s.error else "")
                        for s in retry_spans
                    ]
                    + [
                        "retries amplified prompt tokens and prolonged the request window"
                    ],
                )
            )

        # Context-window overflow.
        for s in trace.spans:
            window = s.attributes.get("context_window")
            used = s.attributes.get("context_used")
            if window and used and used > window:
                findings.append(
                    Finding(
                        agent=self.name,
                        category="context_overflow",
                        title=f"Context window overflow on {s.name}",
                        severity=Severity.high,
                        confidence=0.9,
                        span_ids=[s.id],
                        evidence=[
                            f"context used {used:,} tokens > window {window:,} tokens",
                            "input truncated before generation (tool data dropped)"
                            if s.attributes.get("context_truncated")
                            else "context near/over limit",
                        ],
                    )
                )

        errors = [s for s in trace.spans if s.status == SpanStatus.error]
        if errors and not any(f.category == "latency_spike" for f in findings):
            for s in errors:
                findings.append(
                    Finding(
                        agent=self.name,
                        category="span_error",
                        title=f"Error in {s.name}",
                        severity=Severity.medium,
                        confidence=0.7,
                        span_ids=[s.id],
                        evidence=[s.error or "span reported error status"],
                    )
                )
        return findings
