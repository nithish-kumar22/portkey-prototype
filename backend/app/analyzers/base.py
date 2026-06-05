from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Finding, Trace


class Analyzer(ABC):
    """Base class for a failure-attribution agent."""

    name: str = "agent"
    responsibility: str = ""

    @abstractmethod
    def analyze(self, trace: Trace) -> list[Finding]:
        ...
