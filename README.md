# Portkey AutoOps — LLM Incident Copilot

> **The intelligence layer on top of observability.**
> Portkey shows you *that* an AI workflow failed. AutoOps tells you *why* — and fixes it.

Modern agentic AI failures are rarely a single broken call. They are **cascades**:
a provider latency spike triggers a retry storm, which overflows the context
window, which corrupts a tool call, which degrades the final answer. Logs show
fragments. AutoOps reconstructs the **causal chain**, attributes the **root
cause**, and **autonomously recovers**.

This is a self-contained POC: a multi-agent failure-attribution engine + a
React Flow incident dashboard, driven by realistic synthetic traces that stand
in for what a gateway/observability layer (like Portkey) emits in production.

```
LLM Request → Gateway Trace → Execution Graph Builder → Failure Analyzer Agents
            → Root Cause Engine → Recovery Recommendation → Auto-Healing Action
```

---

## What it does

1. **Ingests traces/logs** from an agentic workflow (Planner → Retriever → Tool → Summarizer).
2. **Reconstructs the execution graph** (NetworkX DAG + causal overlay).
3. **Attributes the failure** via a roster of specialized analyzer agents.
4. **Reconstructs the causal chain** (`latency spike → retry storm → context overflow → malformed tool call → hallucination`).
5. **Recommends + applies recovery** (reroute provider, cap retries, reduce context, rerun retrieval, rollback prompt…).
6. **Generates an incident report** in Markdown.

---

## Quick start

One command (starts both servers):

```bash
./run.sh
```

Then open **http://localhost:5173**, pick a scenario, and hit **Run Incident Analysis**.

<details>
<summary>Manual start</summary>

**Backend** (Python 3.13 recommended — 3.14 lacks some prebuilt wheels):

```bash
cd backend
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api → :8000)
```

</details>

---

## Demo scenarios

| Scenario | Root cause it reconstructs |
| --- | --- |
| **Latency → Retry Storm Cascade** (flagship) | `Provider latency spike → Retry storm → Context overflow → Malformed tool call → Hallucination` |
| **Retrieval Poisoning** | Stale index injects irrelevant chunks → hallucinations / unsupported claims |
| **Prompt Regression (v17 → v18)** | New prompt = +22% longer, +14% hallucination, +19% cost |
| **Healthy Baseline** | Clean run for comparison |

**Suggested live demo:** run the *Latency → Retry Storm Cascade* with `auto-recover` on.
Watch the graph light up red along the causal path, the root cause resolve at
~97% confidence, the recovery actions check off, and the status flip to
**RECOVERED** with a clean re-run trace.

---

## Multi-agent failure attribution

Each agent is a focused analyzer that emits findings with evidence + confidence;
the root-cause engine fuses them into one ranked cause + an ordered causal chain.

| Agent | Responsibility |
| --- | --- |
| **Trace Agent** | Reconstruct flow; detect latency spikes & retry storms, context overflow |
| **Prompt Agent** | Detect prompt regressions across versions |
| **Tool Agent** | Inspect tool-call failures (malformed args, validation) |
| **Cost Agent** | Analyze spend spikes & token inflation |
| **Safety Agent** | Detect hallucinations, retrieval poisoning & drift |

The causal ordering comes from an explicit knowledge base of how LLM-system
failure modes propagate (`backend/app/root_cause.py`), so the output reads like
an incident narrative rather than a flat list of alerts.

---

## Autonomous recovery

Recovery playbooks (`backend/app/recovery.py`) map a diagnosed root cause to
concrete actions that align with gateway primitives:

- `reroute_provider` — fail over to a healthy model (e.g. `openai/gpt-4o → gemini-1.5-flash`)
- `tighten_retry_policy` — cap retries / shorten timeout to stop a retry storm
- `reduce_context` — trim context to stay within the window
- `rerun_retrieval` / `rerank_and_filter` — pin a known-good index, raise relevance floor
- `rollback_prompt` / `canary_new_prompt` — revert a regressed prompt behind quality gates
- `repair_tool_args` — regenerate tool args under strict JSON-schema validation

When `auto-recover` is on, AutoOps simulates a re-run and reports the recovered
duration/cost delta.

---

## Optional: LLM-enriched narrative

The engine is fully deterministic and runs offline. If you set an OpenAI-compatible
key (including a Portkey gateway), AutoOps adds an LLM-written root-cause narrative
on top of the structured findings. It **fails open** — any error falls back to the
deterministic summary.

```bash
cp backend/.env.example backend/.env   # then add your key
```

---

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | status + whether LLM enrichment is enabled |
| `GET` | `/api/scenarios` | available demo scenarios |
| `GET` | `/api/agents` | the analyzer-agent roster |
| `POST` | `/api/incidents/analyze` | `{ scenario_id, auto_recover }` → full incident |

---

## Architecture

```
backend/app/
  models.py        # Pydantic domain model (Trace, Span, Incident, RootCause…)
  simulator.py     # synthetic workflow traces + injected failure cascades
  graph_builder.py # NetworkX execution DAG + causal overlay + critical path
  analyzers/       # multi-agent failure attribution (5 agents)
  root_cause.py    # causal knowledge base → ranked root cause + chain
  recovery.py      # recovery playbooks + incident report generation
  llm.py           # optional OpenAI/Portkey enrichment (fails open)
  engine.py        # trace → graph → findings → root cause → recovery
  main.py          # FastAPI endpoints

frontend/src/
  App.tsx              # dashboard shell, scenario controls
  components/
    GraphCanvas.tsx    # React Flow execution graph (causal edges in red)
    RootCausePanel.tsx # confidence ring, causal-chain breadcrumb, evidence
    RecoveryPanel.tsx  # recovery actions + recovered-trace deltas
    FindingsList.tsx   # per-agent findings cards
    Timeline.tsx       # gantt-style trace timeline
    ReportDrawer.tsx   # generated Markdown incident report
```

### Notable POC simplifications
- **NetworkX** in-process graph instead of Neo4j (no external DB to run).
- **Vite + React** instead of Next.js (same React Flow UI, lighter single dev server).
- **Synthetic traces** with deterministic failure injection instead of a live gateway feed — swap `simulator.py` for a real Portkey/OpenTelemetry ingestor to productionize.

---

## Tech stack

Python · FastAPI · Pydantic · NetworkX · (optional) OpenAI SDK · React · TypeScript · Vite · Tailwind v4 · React Flow (`@xyflow/react`)
