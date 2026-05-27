from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from ai_orchestrator.domain import AgentResult, Evidence, ScenarioRequest


class AgentContext(Dict[str, Any]):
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
        result: Optional[Dict[str, Any]] = None,
        evidence: Optional[List[Evidence]] = None,
        confidence: float = 0.5,
        risks: Optional[List[str]] = None,
        next_actions: Optional[List[str]] = None,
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
