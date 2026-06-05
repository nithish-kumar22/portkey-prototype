import { useEffect, useState } from "react";
import { ReactFlowProvider } from "@xyflow/react";
import { analyze, getAgents, getHealth, getScenarios } from "./api";
import type { AgentInfo, Incident, ScenarioInfo } from "./types";
import GraphCanvas from "./components/GraphCanvas";
import RootCausePanel from "./components/RootCausePanel";
import RecoveryPanel from "./components/RecoveryPanel";
import FindingsList from "./components/FindingsList";
import Timeline from "./components/Timeline";
import ReportButton from "./components/ReportDrawer";
import { fmtMs, fmtUsd } from "./theme";

const STATUS_BADGE: Record<string, string> = {
  failed: "bg-red-500/20 text-red-300 ring-red-500/40",
  degraded: "bg-amber-500/20 text-amber-300 ring-amber-500/40",
  recovered: "bg-emerald-500/20 text-emerald-300 ring-emerald-500/40",
  healthy: "bg-emerald-500/20 text-emerald-300 ring-emerald-500/40",
};

export default function App() {
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([]);
  const [agents, setAgents] = useState<AgentInfo[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [autoRecover, setAutoRecover] = useState(true);
  const [incident, setIncident] = useState<Incident | null>(null);
  const [loading, setLoading] = useState(false);
  const [llmEnabled, setLlmEnabled] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getScenarios(), getAgents(), getHealth()])
      .then(([s, a, h]) => {
        setScenarios(s);
        setAgents(a);
        setSelected(s[0]?.id ?? "");
        setLlmEnabled(h.llm_enrichment);
      })
      .catch((e) => setError(String(e)));
  }, []);

  async function run(scenarioId: string) {
    setLoading(true);
    setError(null);
    try {
      const inc = await analyze(scenarioId, autoRecover);
      setIncident(inc);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-full flex-col">
      {/* Top bar */}
      <header className="flex items-center justify-between border-b border-slate-800 bg-[#0c0f17] px-5 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-600 text-sm font-black text-white">
            ⚯
          </div>
          <div>
            <h1 className="text-[15px] font-bold tracking-tight text-slate-50">
              Portkey AutoOps
            </h1>
            <p className="text-[10px] text-slate-500">
              Autonomous failure attribution &amp; self-healing for LLM systems
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2 text-[10px]">
          <span
            className={`rounded-full px-2 py-1 font-semibold ${
              llmEnabled ? "bg-violet-500/15 text-violet-300" : "bg-slate-800 text-slate-400"
            }`}
          >
            {llmEnabled ? "LLM enrichment ON" : "Heuristic engine"}
          </span>
          <span className="rounded-full bg-slate-800 px-2 py-1 text-slate-400">
            {agents.length} analyzer agents
          </span>
        </div>
      </header>

      {/* Scenario controls */}
      <div className="border-b border-slate-800 bg-[#0a0c12] px-5 py-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1 text-[10px] font-bold uppercase tracking-widest text-slate-500">
            Scenario
          </span>
          {scenarios.map((s) => (
            <button
              key={s.id}
              onClick={() => setSelected(s.id)}
              title={s.description}
              className={`rounded-lg border px-3 py-1.5 text-[12px] font-medium transition ${
                selected === s.id
                  ? "border-indigo-500 bg-indigo-500/15 text-indigo-200"
                  : "border-slate-700 bg-slate-900/50 text-slate-300 hover:border-slate-600"
              }`}
            >
              {s.name}
            </button>
          ))}
          <label className="ml-2 flex cursor-pointer items-center gap-1.5 text-[11px] text-slate-400">
            <input
              type="checkbox"
              checked={autoRecover}
              onChange={(e) => setAutoRecover(e.target.checked)}
              className="accent-emerald-500"
            />
            auto-recover
          </label>
          <button
            disabled={!selected || loading}
            onClick={() => run(selected)}
            className="ml-auto rounded-lg bg-indigo-600 px-4 py-1.5 text-[12px] font-bold text-white shadow-lg shadow-indigo-900/40 transition hover:bg-indigo-500 disabled:opacity-50"
          >
            {loading ? "Analyzing…" : "▶ Run Incident Analysis"}
          </button>
        </div>
        {scenarios.find((s) => s.id === selected) && (
          <p className="mt-2 text-[11px] text-slate-500">
            {scenarios.find((s) => s.id === selected)!.description}
          </p>
        )}
      </div>

      {error && (
        <div className="border-b border-red-900 bg-red-950/40 px-5 py-2 text-[12px] text-red-300">
          {error} — is the backend running on :8000?
        </div>
      )}

      {/* Body */}
      {!incident ? (
        <EmptyState loading={loading} />
      ) : (
        <main className="grid flex-1 grid-cols-1 gap-3 overflow-hidden p-3 lg:grid-cols-[1fr_380px]">
          {/* Left: graph + timeline + findings */}
          <div className="flex min-h-0 flex-col gap-3 overflow-y-auto pr-1">
            <section className="flex items-center justify-between rounded-2xl border border-slate-800 bg-slate-900/40 px-4 py-2.5">
              <div className="flex items-center gap-3">
                <span
                  className={`rounded-full px-2.5 py-1 text-[11px] font-bold uppercase tracking-wide ring-1 ${
                    STATUS_BADGE[incident.status] ?? "bg-slate-800 text-slate-300"
                  }`}
                >
                  {incident.status}
                </span>
                <div>
                  <div className="text-[13px] font-semibold text-slate-100">{incident.title}</div>
                  <div className="font-mono text-[10px] text-slate-500">{incident.id}</div>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <Metric label="Duration" value={fmtMs(incident.trace.total_duration_ms)} />
                <Metric label="Cost" value={fmtUsd(incident.trace.total_cost_usd)} />
                <Metric label="Spans" value={String(incident.trace.spans.length)} />
                <ReportButton markdown={incident.report_markdown} />
              </div>
            </section>

            <section className="relative h-[44vh] min-h-[320px] overflow-hidden rounded-2xl border border-slate-800 bg-[#080a10]">
              <div className="absolute left-3 top-3 z-10 flex gap-3 rounded-lg bg-slate-900/80 px-3 py-1.5 text-[10px] text-slate-400 backdrop-blur">
                <Legend color="#22c55e" label="ok" />
                <Legend color="#eab308" label="degraded" />
                <Legend color="#ef4444" label="error" />
                <Legend color="#ef4444" dashed label="causal link" />
              </div>
              <ReactFlowProvider>
                <GraphCanvas incident={incident} />
              </ReactFlowProvider>
            </section>

            <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-4">
              <Timeline trace={incident.trace} />
            </section>

            <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-4">
              <FindingsList findings={incident.findings} agents={agents} />
            </section>
          </div>

          {/* Right: root cause + recovery */}
          <div className="flex min-h-0 flex-col gap-3 overflow-y-auto pr-1">
            <RootCausePanel rootCause={incident.root_cause} llmEnriched={incident.llm_enriched} />
            <RecoveryPanel
              actions={incident.recovery_actions}
              recoveredTrace={incident.recovered_trace}
              failedTrace={incident.trace}
            />
          </div>
        </main>
      )}
    </div>
  );
}

function EmptyState({ loading }: { loading: boolean }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center text-center">
      <div className="text-5xl">{loading ? "⏳" : "⚯"}</div>
      <p className="mt-4 max-w-md text-sm text-slate-400">
        {loading
          ? "Reconstructing execution graph and attributing failure…"
          : "Pick a failure scenario above and run the Incident Copilot to reconstruct the causal chain, attribute the root cause, and auto-heal."}
      </p>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-right">
      <div className="text-[9px] uppercase tracking-wide text-slate-500">{label}</div>
      <div className="text-[13px] font-bold text-slate-100">{value}</div>
    </div>
  );
}

function Legend({ color, label, dashed }: { color: string; label: string; dashed?: boolean }) {
  return (
    <span className="flex items-center gap-1">
      <span
        className="inline-block h-2.5 w-2.5 rounded-sm"
        style={{
          background: dashed ? "transparent" : color,
          border: dashed ? `1.5px dashed ${color}` : "none",
        }}
      />
      {label}
    </span>
  );
}
