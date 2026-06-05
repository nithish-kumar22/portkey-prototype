from __future__ import annotations

from ..models import Finding, Severity, Trace
from .base import Analyzer

# Heuristic: a single span costing more than this fraction of the trace, while
# also being expensive in absolute terms, is flagged as a spend anomaly.
_SPAN_COST_SHARE = 0.6


class CostAgent(Analyzer):
    """Analyzes spend spikes and token inflation."""

    name = "Cost Agent"
    responsibility = "Analyze spend spikes & token inflation"

    def analyze(self, trace: Trace) -> list[Finding]:
        findings: list[Finding] = []
        total = trace.total_cost_usd or sum(s.cost_usd for s in trace.spans)

        # Token inflation from retries.
        for s in trace.spans:
            if s.retries >= 2 and s.tokens_in > 3000:
                findings.append(
                    Finding(
                        agent=self.name,
                        category="token_inflation",
                        title=f"Token inflation from retries on {s.name}",
                        severity=Severity.medium,
                        confidence=0.66,
                        span_ids=[s.id],
                        evidence=[
                            f"{s.tokens_in:,} input tokens across {s.retries} retries",
                            f"${s.cost_usd:.4f} spent on a failing span",
                        ],
                    )
                )

        cost_delta = next(
            (s.attributes.get("cost_delta_pct") for s in trace.spans
             if s.attributes.get("cost_delta_pct")),
            None,
        )
        if cost_delta and cost_delta >= 15:
            findings.append(
                Finding(
                    agent=self.name,
                    category="cost_spike",
                    title=f"Cost up +{cost_delta}% vs baseline",
                    severity=Severity.low,
                    confidence=0.6,
                    span_ids=[],
                    evidence=[f"trace cost ${total:.4f}", f"+{cost_delta}% vs previous version"],
                )
            )
        return findings
