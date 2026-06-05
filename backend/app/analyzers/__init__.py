"""Multi-agent failure attribution.

Each analyzer is a focused "agent" that inspects a trace and emits `Finding`s
with evidence + confidence. The root-cause engine aggregates them into an
ordered causal chain and a single ranked root cause.
"""
from .base import Analyzer
from .cost_agent import CostAgent
from .prompt_agent import PromptAgent
from .safety_agent import SafetyAgent
from .tool_agent import ToolAgent
from .trace_agent import TraceAgent

ANALYZERS: list[Analyzer] = [
    TraceAgent(),
    PromptAgent(),
    ToolAgent(),
    CostAgent(),
    SafetyAgent(),
]

__all__ = [
    "Analyzer",
    "ANALYZERS",
    "TraceAgent",
    "PromptAgent",
    "ToolAgent",
    "CostAgent",
    "SafetyAgent",
]
