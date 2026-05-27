import logging

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.classify import calculate_score, classify_company
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import AgentResult, Company, ScenarioRequest

logger = logging.getLogger(__name__)


def _to_company(company: object) -> Company:
    if isinstance(company, Company):
        return company

    certs = list(getattr(company, "certificate_keys", []) or [])
    cert_urls = list(getattr(company, "certificate_urls", []) or [])
    normalized = Company(
        name=getattr(company, "name", "Unknown"),
        country=getattr(company, "country", None),
        city=getattr(company, "city", None),
        certifications=certs,
    )
    normalized.source = "famiqs"
    normalized.source_url = cert_urls[0] if cert_urls else None
    normalized.entity_type = "producer"
    normalized.tags = (
        ["PRODUCER", "CERTIFIED", "AVAILABLE"]
        if certs
        else ["PRODUCER", "AVAILABLE"]
    )
    normalized.score = calculate_score(
        {
            "entity_type": normalized.entity_type,
            "partner_count_estimate": normalized.partner_count_estimate,
            "certifications": certs,
        }
    )
    return normalized


class ExtractionNormalizationAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("extraction_normalization")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        dataset = context.get("phase1_dataset")
        if not dataset:
            return self.result(
                status="planned",
                result={
                    "entities_extracted": 0,
                    "documents_processed": 0,
                    "source": "FAMIQS Excel + News sites",
                },
                confidence=0.4,
                next_actions=["Implement HTML, PDF, and spreadsheet extraction adapters."],
            )

        companies = list(dataset.companies) if dataset.companies else []

        classified_companies = []
        classify_attempted = 0
        classify_failed = 0
        use_llm = get_settings().enable_llm_classification
        for raw_company in companies:
            company = _to_company(raw_company)
            try:
                classified = classify_company(company) if use_llm else company
                classified_companies.append(classified)
                classify_attempted += int(use_llm)
            except Exception as e:
                logger.warning(
                    "Classification skipped for %s: %s",
                    getattr(company, "name", "?"),
                    e,
                )
                company.score = calculate_score({})
                company.tags = []
                classified_companies.append(company)
                classify_failed += 1

        # Keep canonical Phase 1 rows intact for the market index; downstream
        # graph/candidate views consume this richer working set from context.
        context["classified_companies"] = classified_companies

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
