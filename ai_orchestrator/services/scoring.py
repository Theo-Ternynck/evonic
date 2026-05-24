from ai_orchestrator.domain import Company, PartnerScore, ScenarioRequest


class PartnerScorer:
    def score(self, scenario: ScenarioRequest, company: Company) -> PartnerScore:
        rationale: list[str] = []
        score = 0.0

        if company.certifications:
            score += 0.2
            rationale.append("Company has certification evidence.")

        product_terms = scenario.product_need.lower().split()
        product_text = " ".join(product.name for product in company.products).lower()
        if any(term in product_text for term in product_terms):
            score += 0.3
            rationale.append("Company product text overlaps with scenario need.")

        if company.country:
            score += 0.1
            rationale.append("Company has a known country location.")

        return PartnerScore(
            company_name=company.name,
            score=min(score, 1.0),
            rationale=rationale,
            risks=[] if rationale else ["Insufficient evidence for a useful score."],
            missing_data=[] if company.evidence else ["Source evidence"],
            evidence=company.evidence,
        )

