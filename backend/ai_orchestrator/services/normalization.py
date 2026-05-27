import hashlib
import re
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from ai_orchestrator.domain.models import (
    AdditiveCategory,
    CanonicalCompany,
    CanonicalIngredient,
    CertificationRelationship,
    FamiqsCertificationRow,
    Phase1Dataset,
    SourceSite,
)

_SPACE_RE = re.compile(r"\s+")
_PARENS_RE = re.compile(r"\(([^)]*)\)")


def clean_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = _SPACE_RE.sub(" ", value).strip()
    return cleaned or None


def canonical_key(*parts: Optional[str]) -> str:
    normalized = "|".join((clean_text(part) or "").casefold() for part in parts)
    digest = hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:16]
    return digest


def normalize_company_name(name: str) -> str:
    cleaned = clean_text(name) or "UNKNOWN COMPANY"
    return cleaned.upper()


def normalize_ingredient_name(name: str) -> str:
    cleaned = clean_text(name) or "NO INGREDIENTS"
    return cleaned


def classify_ingredient(name: str) -> AdditiveCategory:
    value = name.casefold()
    if "methionine" in value or "lysine" in value or "threonine" in value or "arginine" in value:
        return AdditiveCategory.AMINO_ACID
    if (
        "formic acid" in value
        or "propionic acid" in value
        or "butyric" in value
        or "tributyrin" in value
    ):
        return AdditiveCategory.ORGANIC_ACID
    if "saponin" in value or "chili" in value or "capsaicin" in value or "phytogenic" in value:
        return AdditiveCategory.PHYTOGENIC
    if "enzyme" in value or "xylanase" in value or "phytase" in value or "protease" in value:
        return AdditiveCategory.ENZYME
    if "probiotic" in value or "prebiotic" in value or "postbiotic" in value:
        return AdditiveCategory.PRE_PRO_POSTBIOTIC
    if "emulsifier" in value or "lecithin" in value:
        return AdditiveCategory.EMULSIFIER
    return AdditiveCategory.UNKNOWN


def production_method(name: str) -> Optional[str]:
    matches = _PARENS_RE.findall(name)
    if not matches:
        return None
    return clean_text(matches[-1])


class Phase1Normalizer:
    def from_rows(
        self,
        *,
        source_sites: List[SourceSite],
        famiqs_rows: List[FamiqsCertificationRow],
    ) -> Phase1Dataset:
        company_certs: Dict[str, Set[str]] = defaultdict(set)
        company_urls: Dict[str, Set[str]] = defaultdict(set)
        company_lookup: Dict[str, CanonicalCompany] = {}
        ingredient_lookup: Dict[str, CanonicalIngredient] = {}
        relationships: Dict[
            Tuple[str, str, str, str],
            CertificationRelationship,
        ] = {}

        for row in famiqs_rows:
            company_name = normalize_company_name(row.site_name)
            company_id = canonical_key(company_name, row.country, row.city)
            certificate_key = (
                clean_text(row.secondary_key)
                or clean_text(row.primary_key)
                or "unknown"
            )

            if company_id not in company_lookup:
                company_lookup[company_id] = CanonicalCompany(
                    company_id=company_id,
                    name=company_name,
                    country=clean_text(row.country),
                    city=clean_text(row.city),
                    site_type=clean_text(row.site_type),
                )

            company_certs[company_id].add(certificate_key)
            if row.certificate_url:
                company_urls[company_id].add(row.certificate_url)

            ingredient_name = normalize_ingredient_name(row.ingredient_name)
            ingredient_id = canonical_key(ingredient_name)
            if ingredient_id not in ingredient_lookup:
                ingredient_lookup[ingredient_id] = CanonicalIngredient(
                    ingredient_id=ingredient_id,
                    name=ingredient_name,
                    category=classify_ingredient(ingredient_name),
                    production_method=production_method(ingredient_name),
                )

            rel_key = (company_id, ingredient_id, row.primary_key, row.secondary_key)
            relationships[rel_key] = CertificationRelationship(
                company_id=company_id,
                ingredient_id=ingredient_id,
                primary_key=row.primary_key,
                secondary_key=row.secondary_key,
                certificate_url=row.certificate_url,
            )

        companies = []
        for company_id, company in company_lookup.items():
            company.certificate_keys.extend(sorted(company_certs[company_id]))
            company.certificate_urls.extend(sorted(company_urls[company_id]))
            companies.append(company)

        return Phase1Dataset(
            source_sites=source_sites,
            companies=sorted(companies, key=lambda item: item.name),
            ingredients=sorted(ingredient_lookup.values(), key=lambda item: item.name.casefold()),
            relationships=sorted(
                relationships.values(),
                key=lambda item: (item.company_id, item.ingredient_id, item.secondary_key),
            ),
        )
