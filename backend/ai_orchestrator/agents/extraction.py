import asyncio
import logging

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.classify import calculate_score, classify_company
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import AgentResult, Company, ScenarioRequest

logger = logging.getLogger(__name__)

# Limit concurrent OpenAI classification calls so we don't spam the API
# and so the event loop isn't flooded with threads.
_CLASSIFY_SEMAPHORE = asyncio.Semaphore(3)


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


async def _classify_one(company: Company) -> tuple[Company, bool, bool]:
    """Classify a single company via LLM in a thread pool.

    Returns (company, attempted, failed).
    """
    async with _CLASSIFY_SEMAPHORE:
        try:
            result = await asyncio.to_thread(classify_company, company)
            return result, True, False
        except Exception as e:
            logger.warning(
                "Classification skipped for %s: %s",
                getattr(company, "name", "?"),
                e,
            )
            company.score = calculate_score({})
            company.tags = []
            return company, True, True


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

        companies = [_to_company(c) for c in (dataset.companies or [])]

        use_llm = get_settings().enable_llm_classification
        if use_llm:
            # Run classification concurrently in threads (non-blocking).
            # Cap at 50 companies to avoid runaway API costs in demo.
            to_classify = companies[:50]
            rest = companies[50:]
            tasks = [_classify_one(c) for c in to_classify]
            results = await asyncio.gather(*tasks)
            classified_companies = [r[0] for r in results] + rest
            classify_attempted = sum(1 for r in results if r[1])
            classify_failed = sum(1 for r in results if r[2])
        else:
            classified_companies = companies
            classify_attempted = 0
            classify_failed = 0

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
