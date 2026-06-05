import type { Trace } from "../types";
import { STATUS_COLORS, TYPE_ICON, fmtMs } from "../theme";

export default function Timeline({ trace }: { trace: Trace }) {
  const total = trace.total_duration_ms || 1;
  const ordered = [...trace.spans].sort((a, b) => a.start_ms - b.start_ms);

  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">
          Trace Timeline
        </h3>
        <span className="text-[10px] text-slate-600">{fmtMs(trace.total_duration_ms)} total</span>
      </div>
      <div className="space-y-1.5">
        {ordered.map((s) => {
          const c = STATUS_COLORS[s.status];
          const left = (s.start_ms / total) * 100;
          const width = Math.max((s.duration_ms / total) * 100, 1.2);
          return (
            <div key={s.id} className="flex items-center gap-2">
              <div className="flex w-[160px] shrink-0 items-center gap-1.5 truncate text-[11px] text-slate-300">
                <span style={{ color: c.dot }}>{TYPE_ICON[s.type] ?? "•"}</span>
                <span className="truncate">{s.name}</span>
              </div>
              <div className="relative h-4 flex-1 rounded bg-slate-900/60">
                <div
                  className="absolute top-0 h-4 rounded"
                  style={{
                    left: `${left}%`,
                    width: `${width}%`,
                    background: c.bg,
                    border: `1px solid ${c.border}`,
                  }}
                  title={`${s.name} — ${fmtMs(s.duration_ms)}`}
                />
                {s.retries > 0 && (
                  <span
                    className="absolute -top-0.5 text-[9px] text-red-300"
                    style={{ left: `calc(${left}% + ${width}%)` }}
                  >
                    ↻{s.retries}
                  </span>
                )}
              </div>
              <span className="w-[52px] shrink-0 text-right text-[10px] text-slate-500">
                {fmtMs(s.duration_ms)}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
