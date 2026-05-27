from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Set

from ai_orchestrator.domain import (
    CanonicalCompany,
    CanonicalIngredient,
    CertificationRelationship,
    Company,
    Evidence,
    Ingredient,
    PartnerScore,
    Phase1Dataset,
    Product,
    ScenarioRequest,
)
from ai_orchestrator.pipelines.ingestion import IngestionPipeline
from ai_orchestrator.services.normalization import classify_ingredient
from ai_orchestrator.services.scoring import PartnerScorer

_DEFAULT_EXCEL = Path(__file__).resolve().parents[2] / "Data_Sources.xlsx"
_SCENARIO_KEYWORDS: Dict[str, List[str]] = {
    "speocare_t60_supplier": ["tributyrin", "butyr", "butyric"],
    "phytogenic_eimeria_mix": ["saponin", "phytogenic", "eimeria", "plant"],
    "post_weaning_diarrhea_combination": ["formic", "chili", "capsaicin", "organic acid"],
}


@lru_cache(maxsize=1)
def load_phase1_dataset(excel_path: Optional[str] = None) -> Phase1Dataset:
    path = Path(excel_path) if excel_path else _DEFAULT_EXCEL
    pipeline = IngestionPipeline()
    return pipeline.build_dataset_from_excel(path)


def scenario_keywords(scenario: ScenarioRequest) -> List[str]:
    preset = _SCENARIO_KEYWORDS.get(scenario.scenario_id, [])
    from_need = [t for t in scenario.product_need.lower().split() if len(t) > 3]
    from_specs: List[str] = []
    for spec in scenario.specifications:
        from_specs.extend(t for t in spec.lower().split() if len(t) > 3)
    from_constraints: List[str] = []
    for constraint in scenario.constraints:
        from_constraints.extend(t for t in constraint.lower().split() if len(t) > 3)
    if scenario.target_species:
        from_constraints.extend(
            t for t in scenario.target_species.lower().split() if len(t) > 3
        )
    combined = list(dict.fromkeys(preset + from_need + from_specs + from_constraints))
    return combined or [scenario.product_need.lower()]


def _ingredient_matches(ingredient: CanonicalIngredient, keywords: List[str]) -> bool:
    name = ingredient.name.casefold()
    return any(kw in name for kw in keywords)


def _company_from_canonical(
    company: CanonicalCompany,
    ingredient_names: List[str],
    relationships: List[CertificationRelationship],
) -> Company:
    certs = sorted(
        {
            rel.primary_key
            for rel in relationships
            if rel.company_id == company.company_id and rel.primary_key
        }
    )
    evidence: List[Evidence] = []
    for url in company.certificate_urls[:3]:
        evidence.append(
            Evidence(
                source_name="FAMIQS",
                title=company.name,
                quote_or_fact=f"Certified site: {url}",
                confidence=0.75,
            )
        )
    products: List[Product] = []
    if ingredient_names:
        products.append(
            Product(
                name=ingredient_names[0],
                ingredients=[
                    Ingredient(
                        name=name,
                        category=classify_ingredient(name),
                    )
                    for name in ingredient_names[:5]
                ],
                specifications=ingredient_names[:5],
            )
        )

    return Company(
        name=company.name,
        country=company.country,
        city=company.city,
        certifications=certs,
        products=products,
        evidence=evidence,
    )


def build_company_candidates(
    dataset: Phase1Dataset,
    scenario: ScenarioRequest,
    *,
    limit: int = 150,
) -> List[Company]:
    keywords = scenario_keywords(scenario)
    ingredient_by_id = {i.ingredient_id: i for i in dataset.ingredients}
    matching_ingredient_ids = {
        iid
        for iid, ing in ingredient_by_id.items()
        if _ingredient_matches(ing, keywords)
    }
    if not matching_ingredient_ids:
        matching_ingredient_ids = set(ingredient_by_id.keys())

    company_ingredients: Dict[str, List[str]] = {}
    company_rels: Dict[str, List[CertificationRelationship]] = {}
    for rel in dataset.relationships:
        if rel.ingredient_id not in matching_ingredient_ids:
            continue
        ing_name = ingredient_by_id[rel.ingredient_id].name
        company_ingredients.setdefault(rel.company_id, []).append(ing_name)
        company_rels.setdefault(rel.company_id, []).append(rel)

    company_by_id = {c.company_id: c for c in dataset.companies}
    candidates: List[Company] = []
    for company_id, ing_names in company_ingredients.items():
        company = company_by_id.get(company_id)
        if not company:
            continue
        unique_names = list(dict.fromkeys(ing_names))
        candidates.append(
            _company_from_canonical(
                company,
                unique_names,
                company_rels.get(company_id, []),
            )
        )
        if len(candidates) >= limit:
            break
    return candidates


class MarketIndexService:
    def __init__(self, dataset: Optional[Phase1Dataset] = None) -> None:
        self.dataset = dataset or load_phase1_dataset()
        self.scorer = PartnerScorer()

    def rank_partners(
        self,
        scenario: ScenarioRequest,
        *,
        top_n: int = 10,
    ) -> List[PartnerScore]:
        candidates = build_company_candidates(self.dataset, scenario)
        scored = [self.scorer.score(scenario, company) for company in candidates]
        scored.sort(key=lambda item: item.score, reverse=True)
        # Deduplicate by company name, keeping the highest-scoring entry
        seen: Set[str] = set()
        unique: List[PartnerScore] = []
        for s in scored:
            key = s.company_name.strip().casefold()
            if key not in seen:
                seen.add(key)
                unique.append(s)
        return [s for s in unique[:top_n] if s.score > 0]
