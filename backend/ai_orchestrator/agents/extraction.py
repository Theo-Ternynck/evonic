import logging

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.classify import calculate_score, classify_company
from ai_orchestrator.domain import AgentResult, ScenarioRequest

logger = logging.getLogger(__name__)


class ExtractionNormalizationAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("extraction_normalization")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        dataset = context.get("phase1_dataset")
        if not dataset:
            return self.result(
                status="planned",
                result={"entities_extracted": 0, "documents_processed": 0, "source": "FAMIQS Excel + News sites"},
                confidence=0.4,
                next_actions=["Implement HTML, PDF, and spreadsheet extraction adapters."],
            )

        companies = list(dataset.companies) if dataset.companies else []

        classified_companies = []
        classify_attempted = 0
        classify_failed = 0
        for company in companies:
            try:
                classified = classify_company(company)
                classified_companies.append(classified)
                classify_attempted += 1
            except Exception as e:
                logger.warning("Classification skipped for %s: %s", getattr(company, "name", "?"), e)
                company.score = calculate_score({})
                company.tags = []
                classified_companies.append(company)
                classify_failed += 1

        # Write classified companies back so downstream agents can use them
        if classified_companies:
            dataset.companies = classified_companies

        return self.result(
            status="completed",
            result={
                "entities_extracted": len(classified_companies),
                "documents_processed": 1,
                "source": "FAMIQS Excel + News sites",
                "classified": classify_attempted,
                "classify_failed": classify_failed,
            },
            confidence=0.8,
            next_actions=[],
        )
