import type { AgentInfo, Incident, ScenarioInfo } from "./types";

const BASE = "/api";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json() as Promise<T>;
}

export async function getHealth(): Promise<{
  status: string;
  version: string;
  llm_enrichment: boolean;
}> {
  return json(await fetch(`${BASE}/health`));
}

export async function getScenarios(): Promise<ScenarioInfo[]> {
  return json(await fetch(`${BASE}/scenarios`));
}

export async function getAgents(): Promise<AgentInfo[]> {
  return json(await fetch(`${BASE}/agents`));
}

export async function analyze(
  scenarioId: string,
  autoRecover = true
): Promise<Incident> {
  return json(
    await fetch(`${BASE}/incidents/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario_id: scenarioId, auto_recover: autoRecover }),
    })
  );
}
