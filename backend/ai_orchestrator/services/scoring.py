from typing import Dict, List

from ai_orchestrator.domain import Company, PartnerScore, ScenarioRequest

_REGION_HINTS: Dict[str, List[str]] = {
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
        rationale: List[str] = []
        score = 0.0
        risks: List[str] = []

        # Certification quality: base 0.10 + up to 0.10 for multiple certs
        if company.certifications:
            cert_bonus = min(0.10, len(company.certifications) * 0.02)
            score += 0.10 + cert_bonus
            rationale.append(
                f"FAMIQS certification confirmed ({len(company.certifications)} cert record(s))."
            )

        # Keyword match quality: base 0.20 + up to 0.25 scaled by match density
        product_terms = [t for t in scenario.product_need.lower().split() if len(t) > 3]
        for spec in scenario.specifications:
            product_terms.extend(t for t in spec.lower().split() if len(t) > 3)
        product_text = " ".join(
            product.name
            + " "
            + " ".join(ing.name for product in company.products for ing in product.ingredients)
            for product in company.products
        ).lower()
        if product_terms:
            matched_terms = [t for t in product_terms if t in product_text]
            if matched_terms:
                density = len(matched_terms) / len(product_terms)
                score += 0.20 + 0.25 * density
                rationale.append(
                    "Ingredient portfolio matches "
                    f"{len(matched_terms)}/{len(product_terms)} product keywords."
                )
        elif any(t in product_text for t in ["feed", "additive", "nutrition"]):
            score += 0.03  # Small signal: right industry but no specific keyword match
            rationale.append("General feed/nutrition ingredient match (low specificity).")

        # Market alignment
        if scenario.target_markets and company.country:
            matched = [
                m.country_or_region
                for m in scenario.target_markets
                if _country_matches_market(company.country, m.country_or_region)
            ]
            if matched:
                score += 0.20
                rationale.append(f"Located in or near target market(s): {', '.join(matched)}.")
            else:
                risks.append(
                    f"Site country ({company.country}) not aligned with target markets."
                )

        # Must-have criteria alignment
        constraints_text = " ".join(scenario.constraints).casefold()
        if "famiqs" in constraints_text and company.certifications:
            score += 0.10
            rationale.append("Meets FAMIQS must-have criterion.")
        if "organic" in constraints_text and "organic" not in product_text:
            risks.append("Organic requirement not verified in certification data.")

        # Evidence depth bonus: up to 0.05
        if company.evidence:
            score += min(0.05, len(company.evidence) * 0.02)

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
