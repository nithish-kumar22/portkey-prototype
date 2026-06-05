import { Handle, Position } from "@xyflow/react";
import type { SpanStatus } from "../types";
import { STATUS_COLORS, TYPE_ICON, fmtMs, fmtUsd } from "../theme";

export interface SpanNodeData {
  label: string;
  type: string;
  status: SpanStatus;
  duration_ms: number;
  cost_usd: number;
  model?: string | null;
  provider?: string | null;
  isRoot: boolean;
  retries?: number;
  [key: string]: unknown;
}

export default function SpanNode({ data }: { data: SpanNodeData }) {
  const c = STATUS_COLORS[data.status];
  return (
    <div
      className={`rounded-xl border px-3 py-2 w-[210px] backdrop-blur-sm ${
        data.status === "error" ? "node-pulse" : ""
      }`}
      style={{
        background: c.bg,
        borderColor: c.border,
        boxShadow: data.isRoot ? `0 0 0 2px ${c.border}, 0 8px 24px rgba(239,68,68,0.25)` : "0 4px 14px rgba(0,0,0,0.35)",
      }}
    >
      <Handle type="target" position={Position.Left} style={{ background: "#475569", border: "none" }} />
      <div className="flex items-center gap-2">
        <span className="text-base leading-none" style={{ color: c.dot }}>
          {TYPE_ICON[data.type] ?? "•"}
        </span>
        <span className="text-[13px] font-semibold text-slate-100 truncate">{data.label}</span>
      </div>
      <div className="mt-1 flex items-center gap-2 text-[10px] uppercase tracking-wide text-slate-400">
        <span>{data.type}</span>
        {data.model && <span className="text-slate-500">· {data.model}</span>}
      </div>
      <div className="mt-1.5 flex items-center justify-between text-[11px]">
        <span style={{ color: c.text }}>{fmtMs(data.duration_ms)}</span>
        {data.cost_usd > 0 && <span className="text-slate-400">{fmtUsd(data.cost_usd)}</span>}
        {!!data.retries && data.retries > 0 && (
          <span className="text-red-300">↻{data.retries}</span>
        )}
      </div>
      {data.isRoot && (
        <div className="mt-1 text-[9px] font-bold uppercase tracking-widest text-red-400">
          ◀ root cause
        </div>
      )}
      <Handle type="source" position={Position.Right} style={{ background: "#475569", border: "none" }} />
    </div>
  );
}
