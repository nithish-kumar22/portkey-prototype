import type { RootCause } from "../types";

function ConfidenceRing({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const r = 26;
  const circ = 2 * Math.PI * r;
  const dash = (value * circ).toFixed(1);
  const color = value >= 0.85 ? "#22c55e" : value >= 0.6 ? "#eab308" : "#f97316";
  return (
    <div className="relative h-[72px] w-[72px] shrink-0">
      <svg width="72" height="72" className="-rotate-90">
        <circle cx="36" cy="36" r={r} fill="none" stroke="#1e293b" strokeWidth="7" />
        <circle
          cx="36"
          cy="36"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="7"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circ}`}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-lg font-bold text-slate-100">{pct}%</span>
        <span className="text-[8px] uppercase tracking-wide text-slate-500">conf</span>
      </div>
    </div>
  );
}

export default function RootCausePanel({
  rootCause,
  llmEnriched,
}: {
  rootCause: RootCause | null;
  llmEnriched: boolean;
}) {
  if (!rootCause) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-4">
        <div className="text-sm font-semibold text-emerald-300">No failure detected</div>
        <p className="mt-1 text-xs text-slate-400">
          This run completed cleanly. Use it as a healthy baseline for comparison.
        </p>
      </div>
    );
  }

  const chainNodes = rootCause.causal_chain.length
    ? [rootCause.causal_chain[0].cause, ...rootCause.causal_chain.map((c) => c.effect)]
    : [rootCause.root_cause];

  return (
    <div className="rounded-2xl border border-red-500/30 bg-gradient-to-b from-red-500/5 to-slate-900/40 p-4">
      <div className="flex items-start gap-3">
        <ConfidenceRing value={rootCause.confidence} />
        <div className="min-w-0">
          <div className="text-[10px] font-bold uppercase tracking-widest text-red-400">
            Root Cause
          </div>
          <div className="mt-0.5 text-lg font-bold leading-tight text-slate-50">
            {rootCause.root_cause}
          </div>
          {llmEnriched && (
            <span className="mt-1 inline-block rounded bg-violet-500/15 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-violet-300">
              LLM-enriched narrative
            </span>
          )}
        </div>
      </div>

      <p className="mt-3 text-[13px] leading-relaxed text-slate-300">{rootCause.summary}</p>

      <div className="mt-4">
        <div className="text-[10px] font-bold uppercase tracking-widest text-slate-500">
          Causal Chain
        </div>
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          {chainNodes.map((n, i) => (
            <span key={i} className="flex items-center gap-1.5">
              <span
                className={`rounded-md px-2 py-1 text-[11px] font-medium ${
                  i === 0
                    ? "bg-red-500/20 text-red-200 ring-1 ring-red-500/40"
                    : i === chainNodes.length - 1
                    ? "bg-amber-500/15 text-amber-200 ring-1 ring-amber-500/30"
                    : "bg-slate-800 text-slate-300"
                }`}
              >
                {n}
              </span>
              {i < chainNodes.length - 1 && <span className="text-red-400">→</span>}
            </span>
          ))}
        </div>
      </div>

      {rootCause.evidence.length > 0 && (
        <div className="mt-4">
          <div className="text-[10px] font-bold uppercase tracking-widest text-slate-500">
            Evidence
          </div>
          <ul className="mt-2 space-y-1">
            {rootCause.evidence.map((e, i) => (
              <li key={i} className="flex gap-2 text-[12px] text-slate-300">
                <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-red-400" />
                <span>{e}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
