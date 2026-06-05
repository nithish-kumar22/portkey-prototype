"""Optional LLM enrichment layer.

The Incident Copilot works fully offline via the deterministic analyzers. If an
OpenAI-compatible key is configured (including a Portkey gateway URL), this
layer asks an LLM to write a crisp natural-language root-cause narrative on top
of the structured findings. It fails open: any error returns None and the
deterministic summary is used.
"""
from __future__ import annotations

import json
import os

from .models import Finding, RootCause, Trace


def is_enabled() -> bool:
    return bool(os.getenv("OPENAI_API_KEY") or os.getenv("PORTKEY_API_KEY"))


def enrich_root_cause(trace: Trace, findings: list[Finding], rc: RootCause) -> str | None:
    if not is_enabled():
        return None
    try:
        from openai import OpenAI
    except Exception:
        return None

    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("PORTKEY_BASE_URL")
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("PORTKEY_API_KEY")
    model = os.getenv("AUTOOPS_MODEL", "gpt-4o-mini")

    try:
        client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)
        payload = {
            "query": trace.query,
            "root_cause": rc.root_cause,
            "causal_chain": [f"{c.cause} -> {c.effect}" for c in rc.causal_chain],
            "findings": [
                {"agent": f.agent, "title": f.title, "evidence": f.evidence}
                for f in findings
            ],
        }
        resp = client.chat.completions.create(
            model=model,
            temperature=0.2,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an SRE incident copilot for LLM systems. Given "
                        "structured failure findings, write a 2-3 sentence root-cause "
                        "narrative an on-call engineer can act on. Be specific and concise."
                    ),
                },
                {"role": "user", "content": json.dumps(payload)},
            ],
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return None
