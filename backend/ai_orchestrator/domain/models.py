from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl

UTC = timezone.utc


class AdditiveCategory(str, Enum):
    AMINO_ACID = "amino_acid"
    ORGANIC_ACID = "organic_acid"
    PHYTOGENIC = "phytogenic"
    PRE_PRO_POSTBIOTIC = "pre_pro_postbiotic"
    EMULSIFIER = "emulsifier"
    ENZYME = "enzyme"
    COMBINATION = "combination"
    UNKNOWN = "unknown"


class Evidence(BaseModel):
    source_url: Optional[HttpUrl] = None
    source_name: str
    title: Optional[str] = None
    quote_or_fact: str
    captured_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)


class Ingredient(BaseModel):
    name: str
    category: AdditiveCategory = AdditiveCategory.UNKNOWN
    aliases: List[str] = Field(default_factory=list)


class Product(BaseModel):
    name: str
    ingredients: List[Ingredient] = Field(default_factory=list)
    specifications: List[str] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)


class Company(BaseModel):
    name: str
    country: Optional[str] = None
    city: Optional[str] = None
    website: Optional[HttpUrl] = None
    certifications: List[str] = Field(default_factory=list)
    products: List[Product] = Field(default_factory=list)
    distributors: List[str] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)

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
    specifications: List[str] = Field(default_factory=list)
    target_species: Optional[str] = None
    target_markets: List[DistributionVolume] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)


class PartnerScore(BaseModel):
    company_name: str
    score: float = Field(ge=0.0, le=1.0)
    rationale: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    missing_data: List[str] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)


class CompanyProfile(BaseModel):
    company_name: str
    country: str
    website_url: HttpUrl
    product_local_name: str
    product_url: HttpUrl
    company_type: str
    partnership_count: int = Field(ge=0, le=10)
    available_for_partnership: bool
    production_capacity_tons_year: Optional[int] = Field(default=None, ge=0)
    markets_active: List[str] = Field(default_factory=list)
    lat: float
    lng: float
    score: int = Field(ge=10, le=100)
    exclusivity_candidate: bool


class BusinessScenario(BaseModel):
    name: str
    setup_type: str
    target_markets: List[DistributionVolume] = Field(default_factory=list)
    landed_cost_assumptions: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)


class BriefingPackage(BaseModel):
    scenario_id: str
    summary: str
    partner_scores: List[PartnerScore] = Field(default_factory=list)
    business_scenarios: List[BusinessScenario] = Field(default_factory=list)
    required_documents: List[str] = Field(default_factory=list)
    regulatory_checks: List[str] = Field(default_factory=list)
    open_questions: List[str] = Field(default_factory=list)


class AgentResult(BaseModel):
    agent_name: str
    status: str
    result: Dict[str, Any] = Field(default_factory=dict)
    evidence: List[Evidence] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    risks: List[str] = Field(default_factory=list)
    next_actions: List[str] = Field(default_factory=list)


class SourceSite(BaseModel):
    url: str
    sector: Optional[str] = None
    region: Optional[str] = None
    language: Optional[str] = None
    source_type: str = "news"
    priority: int = 100


class FamiqsCertificationRow(BaseModel):
    primary_key: str
    secondary_key: str
    ingredient_name: str
    site_name: str
    site_type: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    certificate_url: Optional[str] = None


class CanonicalCompany(BaseModel):
    company_id: str
    name: str
    country: Optional[str] = None
    city: Optional[str] = None
    site_type: Optional[str] = None
    certificate_keys: List[str] = Field(default_factory=list)
    certificate_urls: List[str] = Field(default_factory=list)


class CanonicalIngredient(BaseModel):
    ingredient_id: str
    name: str
    category: AdditiveCategory = AdditiveCategory.UNKNOWN
    production_method: Optional[str] = None


class CertificationRelationship(BaseModel):
    company_id: str
    ingredient_id: str
    primary_key: str
    secondary_key: str
    certificate_url: Optional[str] = None
    evidence_source: str = "FAMIQS"


class Phase1Dataset(BaseModel):
    source_sites: List[SourceSite]
    companies: List[CanonicalCompany]
    ingredients: List[CanonicalIngredient]
    relationships: List[CertificationRelationship]


class Phase1IngestionSummary(BaseModel):
    source_sites: int
    companies: int
    ingredients: int
    relationships: int
    postgres_written: bool = False
    neo4j_written: bool = False
    qdrant_written: bool = False
