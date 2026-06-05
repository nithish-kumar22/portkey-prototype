import { useState } from "react";
import type { AgentInfo, Finding } from "../types";
import { SEVERITY_COLORS } from "../theme";

export default function FindingsList({
  findings,
  agents,
}: {
  findings: Finding[];
  agents: AgentInfo[];
}) {
  const byAgent = new Map<string, Finding[]>();
  for (const f of findings) {
    if (!byAgent.has(f.agent)) byAgent.set(f.agent, []);
    byAgent.get(f.agent)!.push(f);
  }

  return (
    <div>
      <div className="mb-2 flex items-center gap-2">
        <h3 className="text-[11px] font-bold uppercase tracking-widest text-slate-400">
          Multi-Agent Findings
        </h3>
        <span className="text-[10px] text-slate-600">
          {findings.length} signal{findings.length === 1 ? "" : "s"} ·{" "}
          {agents.length} agents
        </span>
      </div>
      <div className="grid grid-cols-2 gap-2 lg:grid-cols-3">
        {agents.map((agent) => {
          const fs = byAgent.get(agent.name) ?? [];
          return <AgentCard key={agent.name} agent={agent} findings={fs} />;
        })}
      </div>
    </div>
  );
}

function AgentCard({ agent, findings }: { agent: AgentInfo; findings: Finding[] }) {
  const [open, setOpen] = useState(false);
  const active = findings.length > 0;
  return (
    <div
      className={`rounded-xl border p-3 transition ${
        active
          ? "border-slate-700 bg-slate-900/60"
          : "border-slate-800/60 bg-slate-900/20 opacity-60"
      }`}
    >
      <div className="flex items-center justify-between">
        <span className="text-[12px] font-semibold text-slate-200">{agent.name}</span>
        <span
          className={`h-2 w-2 rounded-full ${active ? "bg-amber-400" : "bg-slate-600"}`}
        />
      </div>
      <div className="mt-0.5 text-[10px] text-slate-500">{agent.responsibility}</div>

      {active ? (
        <ul className="mt-2 space-y-1.5">
          {findings.map((f, i) => (
            <li key={i}>
              <button
                onClick={() => setOpen((o) => (i === 0 ? !o : o))}
                className="flex w-full items-start gap-1.5 text-left"
              >
                <span
                  className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full"
                  style={{ background: SEVERITY_COLORS[f.severity] }}
                />
                <span className="text-[11px] leading-snug text-slate-300">{f.title}</span>
                <span className="ml-auto shrink-0 text-[9px] text-slate-500">
                  {Math.round(f.confidence * 100)}%
                </span>
              </button>
              {(open || findings.length === 1) && f.evidence.length > 0 && (
                <ul className="ml-3 mt-1 space-y-0.5 border-l border-slate-800 pl-2">
                  {f.evidence.map((e, j) => (
                    <li key={j} className="text-[10px] text-slate-500">
                      {e}
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <div className="mt-2 text-[10px] text-slate-600">no anomalies</div>
      )}
    </div>
  );
}
