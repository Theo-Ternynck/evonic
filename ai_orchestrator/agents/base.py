from abc import ABC, abstractmethod
from typing import Any

from ai_orchestrator.domain import AgentResult, Evidence, ScenarioRequest


class AgentContext(dict[str, Any]):
    """Shared task context passed between agents."""


class BaseAgent(ABC):
    name: str

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        """Execute one bounded agent responsibility."""

    def result(
        self,
        *,
        status: str,
        result: dict[str, Any] | None = None,
        evidence: list[Evidence] | None = None,
        confidence: float = 0.5,
        risks: list[str] | None = None,
        next_actions: list[str] | None = None,
    ) -> AgentResult:
        return AgentResult(
            agent_name=self.name,
            status=status,
            result=result or {},
            evidence=evidence or [],
            confidence=confidence,
            risks=risks or [],
            next_actions=next_actions or [],
        )

