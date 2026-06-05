import type { RecoveryAction, Trace } from "../types";
import { fmtMs, fmtUsd } from "../theme";

export default function RecoveryPanel({
  actions,
  recoveredTrace,
  failedTrace,
}: {
  actions: RecoveryAction[];
  recoveredTrace: Trace | null;
  failedTrace: Trace;
}) {
  if (!actions.length) return null;

  return (
    <div className="rounded-2xl border border-emerald-500/30 bg-gradient-to-b from-emerald-500/5 to-slate-900/40 p-4">
      <div className="flex items-center gap-2">
        <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-400">
          Autonomous Recovery
        </span>
        {recoveredTrace && (
          <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wide text-emerald-300">
            self-healed
          </span>
        )}
      </div>

      <ul className="mt-3 space-y-2">
        {actions.map((a, i) => (
          <li key={i} className="flex gap-2.5">
            <span
              className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[10px] ${
                a.applied ? "bg-emerald-500 text-slate-900" : "bg-slate-700 text-slate-300"
              }`}
            >
              {a.applied ? "✓" : "•"}
            </span>
            <div className="min-w-0">
              <div className="text-[12px] font-semibold text-slate-100">
                {a.action.replace(/_/g, " ")}
              </div>
              <div className="text-[11px] text-slate-400">{a.description}</div>
              {a.target && (
                <div className="mt-0.5 font-mono text-[10px] text-emerald-300/80">{a.target}</div>
              )}
            </div>
          </li>
        ))}
      </ul>

      {recoveredTrace && (
        <div className="mt-4 grid grid-cols-3 gap-2">
          <Stat label="Status" value={recoveredTrace.status.toUpperCase()} good />
          <Stat
            label="Duration"
            value={fmtMs(recoveredTrace.total_duration_ms)}
            delta={recoveredTrace.total_duration_ms - failedTrace.total_duration_ms}
            unit="ms"
          />
          <Stat
            label="Cost"
            value={fmtUsd(recoveredTrace.total_cost_usd)}
            delta={recoveredTrace.total_cost_usd - failedTrace.total_cost_usd}
            unit="$"
          />
        </div>
      )}
    </div>
  );
}

function Stat({
  label,
  value,
  good,
  delta,
  unit,
}: {
  label: string;
  value: string;
  good?: boolean;
  delta?: number;
  unit?: string;
}) {
  const improved = delta !== undefined && delta < 0;
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/50 px-2 py-1.5">
      <div className="text-[9px] uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`text-[13px] font-bold ${good ? "text-emerald-300" : "text-slate-100"}`}>
        {value}
      </div>
      {delta !== undefined && (
        <div className={`text-[9px] ${improved ? "text-emerald-400" : "text-slate-500"}`}>
          {improved ? "▼" : "▲"} {unit === "$" ? fmtUsd(Math.abs(delta)) : Math.abs(Math.round(delta)) + (unit ?? "")}
        </div>
      )}
    </div>
  );
}
