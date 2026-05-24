from ai_orchestrator.domain import Company, PartnerScore, ScenarioRequest

_REGION_HINTS: dict[str, list[str]] = {
    "us": ["united states", "usa", "u.s.", "america"],
    "eu": ["europe", "germany", "france", "netherlands", "spain", "italy", "belgium"],
    "uk": ["united kingdom", "england", "britain"],
    "india": ["india"],
    "china": ["china", "prc"],
    "brazil": ["brazil"],
    "south africa": ["south africa"],
}


def _country_matches_market(company_country: str, market: str) -> bool:
    country = company_country.casefold()
    market_key = market.casefold().strip()
    if market_key in country or country in market_key:
        return True
    for hint in _REGION_HINTS.get(market_key, [market_key]):
        if hint in country:
            return True
    return False


class PartnerScorer:
    def score(self, scenario: ScenarioRequest, company: Company) -> PartnerScore:
        rationale: list[str] = []
        score = 0.0
        risks: list[str] = []

        if company.certifications:
            score += 0.2
            rationale.append("Company has FAMIQS certification evidence.")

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
            rationale.append("Certified ingredient matches your product need.")

        if scenario.target_markets and company.country:
            matched = [
                m.country_or_region
                for m in scenario.target_markets
                if _country_matches_market(company.country, m.country_or_region)
            ]
            if matched:
                score += 0.2
                rationale.append(f"Located in or near target market(s): {', '.join(matched)}.")
            else:
                risks.append(
                    f"Site country ({company.country}) not aligned with target markets."
                )

        constraints_text = " ".join(scenario.constraints).casefold()
        if "famiqs" in constraints_text and company.certifications:
            score += 0.1
            rationale.append("Meets FAMIQS-related must-have criterion.")
        if "organic" in constraints_text and "organic" not in product_text:
            risks.append("Organic requirement not verified in certification data.")

        if company.country and not scenario.target_markets:
            score += 0.05
            rationale.append("Company location known.")

        if not rationale:
            risks.append("Insufficient evidence for a useful score.")

        return PartnerScore(
            company_name=company.name,
            score=min(score, 1.0),
            rationale=rationale,
            risks=risks,
            missing_data=[] if company.evidence else ["Source evidence"],
            evidence=company.evidence,
        )
