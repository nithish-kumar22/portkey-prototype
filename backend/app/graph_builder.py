"""Reconstructs an execution DAG from a trace using NetworkX.

Two kinds of edges are produced:
  * "flow"   — structural parent/child execution edges.
  * "causal" — inferred failure-propagation edges, supplied by the root-cause
               engine and overlaid onto the graph so the UI can highlight the
               chain that turned a healthy run into an incident.
"""
from __future__ import annotations

import networkx as nx

from .models import (
    CausalLink,
    ExecutionGraph,
    GraphEdge,
    GraphNode,
    SpanStatus,
    Trace,
)


def build_graph(trace: Trace, causal_chain: list[CausalLink] | None = None) -> ExecutionGraph:
    g = nx.DiGraph()

    by_name: dict[str, str] = {}
    for span in trace.spans:
        g.add_node(span.id)
        by_name.setdefault(span.name, span.id)

    nodes = [
        GraphNode(
            id=s.id,
            label=s.name,
            type=s.type,
            status=s.status,
            duration_ms=s.duration_ms,
            cost_usd=s.cost_usd,
            provider=s.provider,
            model=s.model,
            attributes=s.attributes,
        )
        for s in trace.spans
    ]

    edges: list[GraphEdge] = []
    seen: set[tuple[str, str]] = set()

    # Structural flow edges from parent links...
    for s in trace.spans:
        if s.parent_id and (s.parent_id, s.id) not in seen:
            g.add_edge(s.parent_id, s.id)
            edges.append(GraphEdge(source=s.parent_id, target=s.id, kind="flow"))
            seen.add((s.parent_id, s.id))

    # ...plus sequential edges between sibling steps sharing a parent, so the
    # left-to-right pipeline reads naturally even without explicit links.
    ordered = sorted(trace.spans, key=lambda s: s.start_ms)
    children: dict[str | None, list] = {}
    for s in ordered:
        children.setdefault(s.parent_id, []).append(s)
    for siblings in children.values():
        for prev, cur in zip(siblings, siblings[1:]):
            if (prev.id, cur.id) not in seen:
                edges.append(GraphEdge(source=prev.id, target=cur.id, kind="flow"))
                seen.add((prev.id, cur.id))

    # Overlay causal edges (cause -> effect) resolved by span name.
    if causal_chain:
        for link in causal_chain:
            src = link.span_ids[0] if link.span_ids else by_name.get(link.cause)
            tgt = (
                link.span_ids[1]
                if len(link.span_ids) > 1
                else by_name.get(link.effect)
            )
            if src and tgt:
                edges.append(
                    GraphEdge(source=src, target=tgt, kind="causal", label=link.detail)
                )

    return ExecutionGraph(nodes=nodes, edges=edges)


def critical_path(trace: Trace) -> list[str]:
    """Span ids on the longest-duration path — useful for latency triage."""
    g = nx.DiGraph()
    for s in trace.spans:
        g.add_node(s.id, weight=s.duration_ms)
    for s in trace.spans:
        if s.parent_id:
            g.add_edge(s.parent_id, s.id)
    if g.number_of_nodes() == 0:
        return []
    try:
        return nx.dag_longest_path(g, weight="weight")
    except (nx.NetworkXUnfeasible, nx.NetworkXError):
        return []


def failing_spans(trace: Trace) -> list[str]:
    return [
        s.id for s in trace.spans
        if s.status in (SpanStatus.error, SpanStatus.degraded)
    ]
