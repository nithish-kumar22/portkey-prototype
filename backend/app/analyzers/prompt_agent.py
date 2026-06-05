from __future__ import annotations

from ..models import Finding, Severity, Trace
from .base import Analyzer


class PromptAgent(Analyzer):
    """Detects prompt regressions: which prompt version degraded behavior."""

    name = "Prompt Agent"
    responsibility = "Detect prompt regressions across versions"

    def analyze(self, trace: Trace) -> list[Finding]:
        findings: list[Finding] = []
        for s in trace.spans:
            prev = s.attributes.get("prev_prompt_version")
            cur = s.attributes.get("prompt_version")
            if not prev or not cur:
                continue
            hall_delta = s.attributes.get("hallucination_delta_pct")
            len_delta = s.attributes.get("output_len_delta_pct")
            cost_delta = s.attributes.get("cost_delta_pct")
            if any(d for d in (hall_delta, len_delta, cost_delta)):
                evidence = []
                if len_delta:
                    evidence.append(f"+{len_delta}% longer responses")
                if hall_delta:
                    evidence.append(f"+{hall_delta}% hallucination rate")
                if cost_delta:
                    evidence.append(f"+{cost_delta}% token cost")
                findings.append(
                    Finding(
                        agent=self.name,
                        category="prompt_regression",
                        title=f"Prompt {cur} regressed vs {prev}",
                        severity=Severity.high,
                        confidence=0.84,
                        span_ids=[s.id],
                        evidence=[f"{cur} (rolled out) vs {prev} (previous)"] + evidence,
                    )
                )
        return findings
