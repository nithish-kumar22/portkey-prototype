"""Pipeline orchestration: trace -> graph -> findings -> root cause -> recovery.

This is the end-to-end Incident Copilot run for a single workflow execution.
"""
from __future__ import annotations

import uuid

from . import llm
from .analyzers import ANALYZERS
from .graph_builder import build_graph
from .models import Incident, ScenarioInfo, SpanStatus
from .recovery import apply_recovery, build_report, plan_recovery
from .root_cause import diagnose
from .simulator import SCENARIO_BUILDERS, SCENARIO_META, get_trace


def list_scenarios() -> list[ScenarioInfo]:
    out: list[ScenarioInfo] = []
    for sid in SCENARIO_BUILDERS:
        name, desc = SCENARIO_META[sid]
        # Cheap call just to expose the query text.
        query = get_trace(sid).query
        out.append(ScenarioInfo(id=sid, name=name, description=desc, query=query))
    return out


def agent_roster() -> list[dict]:
    return [{"name": a.name, "responsibility": a.responsibility} for a in ANALYZERS]


def _overall_status(trace) -> str:
    if trace.status == SpanStatus.error:
        return "failed"
    if trace.status == SpanStatus.degraded:
        return "degraded"
    return "healthy"


def run_incident(scenario_id: str, auto_recover: bool = True) -> Incident:
    trace = get_trace(scenario_id)
    name, _ = SCENARIO_META[scenario_id]

    findings = []
    for analyzer in ANALYZERS:
        findings.extend(analyzer.analyze(trace))
    findings.sort(
        key=lambda f: (f.severity.value, f.confidence), reverse=True
    )

    root_cause = diagnose(trace, findings)
    graph = build_graph(trace, root_cause.all_causal_links if root_cause else None)

    incident = Incident(
        id=f"inc_{uuid.uuid4().hex[:8]}",
        scenario_id=scenario_id,
        title=name,
        status=_overall_status(trace),
        trace=trace,
        graph=graph,
        findings=findings,
        root_cause=root_cause,
    )

    # Optional LLM narrative on top of the deterministic diagnosis.
    if root_cause is not None:
        narrative = llm.enrich_root_cause(trace, findings, root_cause)
        if narrative:
            root_cause.summary = narrative
            incident.llm_enriched = True

    if incident.status in ("failed", "degraded"):
        actions = plan_recovery(root_cause)
        incident.recovery_actions = actions
        if auto_recover and actions:
            incident.recovered_trace = apply_recovery(actions)
            incident.status = "recovered"

    incident.report_markdown = build_report(incident)
    return incident
