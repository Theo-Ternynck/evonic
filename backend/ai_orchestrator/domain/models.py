from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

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
