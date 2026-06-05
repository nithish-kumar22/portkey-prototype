import { useMemo } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import type { Incident } from "../types";
import SpanNode, { type SpanNodeData } from "./SpanNode";
import { TYPE_LANE } from "../theme";

const nodeTypes = { span: SpanNode };

const COL_W = 250;
const LANE_H = 130;

export default function GraphCanvas({ incident }: { incident: Incident }) {
  const rootSpanId = useMemo(() => {
    const rc = incident.root_cause;
    if (!rc) return null;
    if (rc.causal_chain.length && rc.causal_chain[0].span_ids.length)
      return rc.causal_chain[0].span_ids[0];
    const f = incident.findings.find((f) => f.category === rc.category);
    return f?.span_ids[0] ?? null;
  }, [incident]);

  const { nodes, edges } = useMemo(() => {
    const ordered = [...incident.trace.spans].sort((a, b) => a.start_ms - b.start_ms);
    const indexById = new Map(ordered.map((s, i) => [s.id, i]));

    const nodes: Node<SpanNodeData>[] = ordered.map((s, i) => ({
      id: s.id,
      type: "span",
      position: { x: i * COL_W, y: (TYPE_LANE[s.type] ?? 0) * LANE_H },
      data: {
        label: s.name,
        type: s.type,
        status: s.status,
        duration_ms: s.duration_ms,
        cost_usd: s.cost_usd,
        model: s.model,
        provider: s.provider,
        retries: s.retries,
        isRoot: s.id === rootSpanId,
      },
    }));

    const edges: Edge[] = incident.graph.edges.map((e, i) => {
      const causal = e.kind === "causal";
      // Causal edges that skip far apart spans get a smoothstep curve.
      const srcIdx = indexById.get(e.source) ?? 0;
      const tgtIdx = indexById.get(e.target) ?? 0;
      const farJump = Math.abs(tgtIdx - srcIdx) > 1;
      return {
        id: `e${i}`,
        source: e.source,
        target: e.target,
        type: causal && farJump ? "smoothstep" : "default",
        animated: causal,
        label: causal ? e.label ?? "causes" : undefined,
        labelStyle: { fill: "#fca5a5", fontSize: 9, fontWeight: 600 },
        labelBgStyle: { fill: "#1a0e12", fillOpacity: 0.9 },
        style: causal
          ? { stroke: "#ef4444", strokeWidth: 2, strokeDasharray: "5 3" }
          : { stroke: "#334155", strokeWidth: 1.5 },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: causal ? "#ef4444" : "#334155",
          width: 16,
          height: 16,
        },
      };
    });

    return { nodes, edges };
  }, [incident, rootSpanId]);

  return (
    <ReactFlow
      key={incident.id}
      nodes={nodes}
      edges={edges}
      nodeTypes={nodeTypes}
      fitView
      fitViewOptions={{ padding: 0.2 }}
      minZoom={0.3}
      maxZoom={1.5}
      proOptions={{ hideAttribution: true }}
      nodesDraggable
      nodesConnectable={false}
    >
      <Background variant={BackgroundVariant.Dots} gap={22} size={1} color="#1e293b" />
      <Controls showInteractive={false} className="!bg-slate-800/80 !border-slate-700" />
    </ReactFlow>
  );
}
