from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, List, Optional

from pydantic import BaseModel, Field, HttpUrl


class AdditiveCategory(StrEnum):
    AMINO_ACID = "amino_acid"
    ORGANIC_ACID = "organic_acid"
    PHYTOGENIC = "phytogenic"
    PRE_PRO_POSTBIOTIC = "pre_pro_postbiotic"
    EMULSIFIER = "emulsifier"
    ENZYME = "enzyme"
    COMBINATION = "combination"
    UNKNOWN = "unknown"


class Evidence(BaseModel):
    source_url: HttpUrl | None = None
    source_name: str
    title: str | None = None
    quote_or_fact: str
    captured_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)


class Ingredient(BaseModel):
    name: str
    category: AdditiveCategory = AdditiveCategory.UNKNOWN
    aliases: list[str] = Field(default_factory=list)


class Product(BaseModel):
    name: str
    ingredients: list[Ingredient] = Field(default_factory=list)
    specifications: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class Company(BaseModel):
    name: str
    country: str | None = None
    city: str | None = None
    website: HttpUrl | None = None
    certifications: list[str] = Field(default_factory=list)
    products: list[Product] = Field(default_factory=list)
    distributors: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)

    # Entity classification
    entity_type: str = "unknown"
    # Valid values: "producer", "trader", "distributor", "toll_manufacturer", "unknown"

    entity_type_confidence: float = 0.0

    # Competitor / exclusivity flags
    is_direct_competitor: bool = False
    is_direct_competitor_reason: Optional[str] = None

    # Partnership availability
    partner_count_estimate: int = 0
    # 0 = OPEN (most attractive), higher = more entangled

    has_exclusive_partner: bool = False
    exclusive_partner_name: Optional[str] = None
    exclusive_partner_market: Optional[str] = None  # e.g. "EU", "US"

    partnership_available: bool = True

    # Tagging system (replaces hard filtering)
    tags: List[str] = Field(default_factory=list)
    # Valid tags: PRODUCER, HIDDEN CHAMPION, DISTRIBUTOR, TRADER,
    #             COMPETITOR, EXCLUSIVE LOCKED, AVAILABLE

    # Scoring
    score: int = 0
    # Populated by classify.py — see scoring formula in STEP 3

    # Relationship graph edges
    relationships: List[dict] = Field(default_factory=list)
    # Each dict: {related_company, relationship_type, market,
    #             evidence_text, evidence_quality, source_url}

    # Source tracking
    source: str = "famiqs"
    # Valid values: "famiqs", "feednavigator", "forum", "website", "llm"
    source_url: Optional[str] = None
    source_date: Optional[str] = None

    # Production geography (required for landed cost scenarios)
    production_location: Optional[str] = None  # country

    # Review flag
    needs_human_review: bool = False
    needs_human_review_reason: Optional[str] = None

    @property
    def is_open_for_partnership(self) -> bool:
        """True when company is a producer with no existing exclusive partners.
        These are Patrick's hidden champions — shown largest in the graph."""
        return (
            self.entity_type in ("producer", "hidden_champion", "toll_manufacturer")
            and self.partner_count_estimate == 0
            and not self.has_exclusive_partner
            and not self.is_direct_competitor
        )


class DistributionVolume(BaseModel):
    country_or_region: str
    tons_per_year: float = Field(gt=0)


class ScenarioRequest(BaseModel):
    scenario_id: str
    title: str
    product_need: str
    specifications: list[str] = Field(default_factory=list)
    target_species: str | None = None
    target_markets: list[DistributionVolume] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class PartnerScore(BaseModel):
    company_name: str
    score: float = Field(ge=0.0, le=1.0)
    rationale: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    missing_data: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class BusinessScenario(BaseModel):
    name: str
    setup_type: str
    target_markets: list[DistributionVolume] = Field(default_factory=list)
    landed_cost_assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class BriefingPackage(BaseModel):
    scenario_id: str
    summary: str
    partner_scores: list[PartnerScore] = Field(default_factory=list)
    business_scenarios: list[BusinessScenario] = Field(default_factory=list)
    required_documents: list[str] = Field(default_factory=list)
    regulatory_checks: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)


class AgentResult(BaseModel):
    agent_name: str
    status: str
    result: dict[str, Any] = Field(default_factory=dict)
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    risks: list[str] = Field(default_factory=list)
    next_actions: list[str] = Field(default_factory=list)


class SourceSite(BaseModel):
    url: str
    sector: str | None = None
    region: str | None = None
    language: str | None = None
    source_type: str = "news"


class FamiqsCertificationRow(BaseModel):
    primary_key: str
    secondary_key: str
    ingredient_name: str
    site_name: str
    site_type: str | None = None
    country: str | None = None
    city: str | None = None
    certificate_url: str | None = None


class CanonicalCompany(BaseModel):
    company_id: str
    name: str
    country: str | None = None
    city: str | None = None
    site_type: str | None = None
    certificate_keys: list[str] = Field(default_factory=list)
    certificate_urls: list[str] = Field(default_factory=list)


class CanonicalIngredient(BaseModel):
    ingredient_id: str
    name: str
    category: AdditiveCategory = AdditiveCategory.UNKNOWN
    production_method: str | None = None


class CertificationRelationship(BaseModel):
    company_id: str
    ingredient_id: str
    primary_key: str
    secondary_key: str
    certificate_url: str | None = None
    evidence_source: str = "FAMIQS"


class Phase1Dataset(BaseModel):
    source_sites: list[SourceSite]
    companies: list[CanonicalCompany]
    ingredients: list[CanonicalIngredient]
    relationships: list[CertificationRelationship]


class Phase1IngestionSummary(BaseModel):
    source_sites: int
    companies: int
    ingredients: int
    relationships: int
    postgres_written: bool = False
    neo4j_written: bool = False
    qdrant_written: bool = False
