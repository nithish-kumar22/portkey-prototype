"""Portkey AutoOps API.

Endpoints power the Incident Copilot dashboard:
  GET  /api/health
  GET  /api/scenarios          -> available demo scenarios
  GET  /api/agents             -> the analyzer-agent roster
  POST /api/incidents/analyze  -> full incident (graph, findings, root cause,
                                  recovery, recovered trace, report)
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from . import __version__, llm
from .engine import agent_roster, list_scenarios, run_incident
from .models import Incident, ScenarioInfo

app = FastAPI(title="Portkey AutoOps", version=__version__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    scenario_id: str
    auto_recover: bool = True


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": __version__, "llm_enrichment": llm.is_enabled()}


@app.get("/api/scenarios", response_model=list[ScenarioInfo])
def scenarios() -> list[ScenarioInfo]:
    return list_scenarios()


@app.get("/api/agents")
def agents() -> list[dict]:
    return agent_roster()


@app.post("/api/incidents/analyze", response_model=Incident)
def analyze(req: AnalyzeRequest) -> Incident:
    try:
        return run_incident(req.scenario_id, auto_recover=req.auto_recover)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown scenario '{req.scenario_id}'")
