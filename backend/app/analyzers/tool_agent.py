from __future__ import annotations

from ..models import Finding, Severity, SpanType, Trace
from .base import Analyzer


class ToolAgent(Analyzer):
    """Inspects tool calls for malformed args, validation errors, missing data."""

    name = "Tool Agent"
    responsibility = "Inspect tool-call failures"

    def analyze(self, trace: Trace) -> list[Finding]:
        findings: list[Finding] = []
        for s in trace.spans:
            if s.type != SpanType.tool:
                continue
            if s.attributes.get("valid_json") is False or (
                s.error and "malformed" in (s.error or "").lower()
            ):
                evidence = [s.error or "tool returned malformed output"]
                raw = s.attributes.get("raw_args")
                if raw:
                    evidence.append(f"raw args: {raw}")
                caused_by = s.attributes.get("caused_by")
                if caused_by:
                    evidence.append(f"upstream cause: {caused_by}")
                findings.append(
                    Finding(
                        agent=self.name,
                        category="tool_failure",
                        title=f"Malformed tool call: {s.name}",
                        severity=Severity.high,
                        confidence=0.82,
                        span_ids=[s.id],
                        evidence=evidence,
                    )
                )
        return findings
