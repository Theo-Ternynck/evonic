from ai_orchestrator.domain import Company, PartnerScore, ScenarioRequest


class PartnerScorer:
    def score(self, scenario: ScenarioRequest, company: Company) -> PartnerScore:
        rationale: list[str] = []
        score = 0.0

        if company.certifications:
            score += 0.2
            rationale.append("Company has certification evidence.")

        product_terms = [t for t in scenario.product_need.lower().split() if len(t) > 3]
        for spec in scenario.specifications:
            product_terms.extend(t for t in spec.lower().split() if len(t) > 3)
        product_text = " ".join(
            product.name
            + " "
            + " ".join(ing.name for product in company.products for ing in product.ingredients)
            for product in company.products
        ).lower()
        if any(term in product_text for term in product_terms):
            score += 0.4
            rationale.append("Certified ingredient text overlaps with scenario need.")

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

