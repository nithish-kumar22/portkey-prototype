from __future__ import annotations

from ..models import Finding, Severity, Trace
from .base import Analyzer

_HALLUCINATION_THRESHOLD = 0.25
_RELEVANCE_FLOOR = 0.5


class SafetyAgent(Analyzer):
    """Detects hallucinations, retrieval poisoning, guardrail-relevant drift."""

    name = "Safety Agent"
    responsibility = "Detect hallucinations, retrieval poisoning & drift"

    def analyze(self, trace: Trace) -> list[Finding]:
        findings: list[Finding] = []

        for s in trace.spans:
            poisoned = s.attributes.get("poisoned_chunks", 0)
            relevance = s.attributes.get("avg_relevance")
            if poisoned and poisoned >= 1 and relevance is not None and relevance < _RELEVANCE_FLOOR:
                baseline = s.attributes.get("relevance_baseline")
                ev = [
                    f"{poisoned} of {s.attributes.get('chunks', '?')} retrieved chunks irrelevant",
                    f"avg relevance {relevance:.2f}"
                    + (f" vs baseline {baseline:.2f}" if baseline else ""),
                ]
                if s.attributes.get("index_version"):
                    ev.append(f"index version {s.attributes['index_version']}")
                findings.append(
                    Finding(
                        agent=self.name,
                        category="retrieval_poisoning",
                        title="Retrieval poisoning: irrelevant chunks injected",
                        severity=Severity.high,
                        confidence=0.8,
                        span_ids=[s.id],
                        evidence=ev,
                    )
                )

            hall = s.attributes.get("hallucination_score")
            if hall is not None and hall >= _HALLUCINATION_THRESHOLD:
                ev = [f"hallucination score {hall:.2f} (threshold {_HALLUCINATION_THRESHOLD})"]
                if s.attributes.get("unsupported_claims"):
                    ev.append(f"{s.attributes['unsupported_claims']} unsupported claims")
                if s.attributes.get("answer_quality") is not None:
                    ev.append(f"answer quality dropped to {s.attributes['answer_quality']:.2f}")
                if s.attributes.get("missing_tool_data"):
                    ev.append("answer generated without tool data (truncated)")
                findings.append(
                    Finding(
                        agent=self.name,
                        category="hallucination",
                        title=f"Elevated hallucination in {s.name}",
                        severity=Severity.medium if hall < 0.5 else Severity.high,
                        confidence=0.74,
                        span_ids=[s.id],
                        evidence=ev,
                    )
                )
        return findings
