from __future__ import annotations

import re
from collections import defaultdict

from ai_orchestrator.webscraper.extractors import split_sentences
from ai_orchestrator.webscraper.models import (
    CompanyMention,
    EvidenceCandidate,
    ProductTermMatch,
    RelationshipCandidate,
)

PRODUCT_TERMS: dict[str, tuple[str, list[str]]] = {
    "tributyrin": ("organic_acid", ["glycerol tributyrate", "butyric acid triglyceride", "butyric acid", "butyrate"]),
    "formic acid": ("organic_acid", ["formate", "organic acid", "acidifier"]),
    "saponins": ("phytogenic", ["saponin", "yucca", "quillaja", "soapbark", "eimeria", "coccidiosis"]),
    "capsaicin": ("phytogenic", ["chili powder", "chilli powder", "red pepper extract", "capsicum"]),
    "phytogenic": ("phytogenic", ["botanical", "plant extract", "essential oil"]),
    "enzyme": ("enzyme", ["enzymes", "phytase", "xylanase", "protease", "amylase", "beta-mannanase", "mannanase"]),
    "probiotic": ("pre_pro_postbiotic", ["probiotics", "bacillus", "lactobacillus", "microbiome"]),
    "prebiotic": ("pre_pro_postbiotic", ["prebiotics", "mos", "fos", "inulin"]),
    "postbiotic": ("pre_pro_postbiotic", ["postbiotics", "inactive yeast", "yeast culture"]),
    "amino acid": ("amino_acid", ["methionine", "lysine", "threonine", "tryptophan"]),
    "emulsifier": ("emulsifier", ["emulsifiers", "lysolecithin", "lecithin"]),
    "mycotoxin binder": ("feed_additive", ["mycotoxin", "don binder", "toxin binder", "aflatoxin"]),
}

_COMPANY_SUFFIXES = (
    "AB", "AG", "AS", "A/S", "BV", "B.V.",
    "Co", "Co.", "Company", "Corp", "Corp.", "Corporation",
    "GmbH", "Group",
    "Inc", "Inc.", "Incorporated",
    "Limited", "LLC", "Ltd", "Ltd.",
    "PLC", "Pty", "SA", "S.A.", "SAS", "SL", "S.p.A.", "SpA", "SRL", "Srl",
    "Nutrition", "Biosciences", "Biotech", "Animal Health",
)

_COMPANY_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9&.''\-]*(?:\s+[A-Z][A-Za-z0-9&.''\-]*){0,5}\s+(?:"
    + "|".join(re.escape(suffix) for suffix in _COMPANY_SUFFIXES)
    + r"))\b"
)

# Well-known industry brands that appear without a legal suffix.
_KNOWN_COMPANY_HINTS = [
    "AB Vista", "ADM", "Adisseo", "Agrifirm", "Alltech",
    "BASF", "Cargill", "Chr. Hansen", "Danisco",
    "DSM", "dsm-firmenich", "Evonik", "Kemin",
    "Lallemand", "Lumis", "Norel", "Novonesis", "Novozymes",
    "Nutreco", "Pancosma", "Perstorp", "Phibro",
    "Provimi", "Trouw Nutrition", "Vetagro",
]

# Common geographic/location words that should never be part of a company name
_GEO_TOKENS = {
    "atlanta", "georgia", "florida", "texas", "california", "chicago",
    "beijing", "shanghai", "london", "paris", "berlin", "amsterdam",
    "brussels", "washington", "virginia", "maryland", "illinois",
    "pennsylvania", "ohio", "michigan", "carolina", "new york",
    "united states", "united kingdom", "european", "latin america",
    "south africa", "new zealand", "australia", "canada",
}

_RELATIONSHIP_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "partnered_with",
        re.compile(r"(?P<a>{company}).{{0,80}}\b(partnered|partnership|collaborated|teamed up|joint venture)\b.{{0,80}}(?P<b>{company})", re.I),
    ),
    (
        "acquired",
        re.compile(r"(?P<a>{company}).{{0,80}}\b(acquired|bought|purchased|took over)\b.{{0,80}}(?P<b>{company})", re.I),
    ),
    (
        "distributed_by",
        re.compile(r"(?P<a>{company}).{{0,80}}\b(distributed by|distribution agreement with|distributor)\b.{{0,80}}(?P<b>{company})", re.I),
    ),
    (
        "supplies",
        re.compile(r"(?P<a>{company}).{{0,80}}\b(supplies|supplied|supplier to|provides|manufactures)\b.{{0,80}}(?P<b>{company})", re.I),
    ),
]


def extract_web_intelligence(
    *,
    url: str,
    title: str | None,
    text: str,
) -> tuple[list[CompanyMention], list[ProductTermMatch], list[EvidenceCandidate], list[RelationshipCandidate]]:
    combined = f"{title or ''}\n{text}"
    companies = extract_companies(combined)
    product_terms = extract_product_terms(combined)
    evidence = extract_evidence(url=url, text=text, companies=companies, product_terms=product_terms)
    relationships = extract_relationships(text=text, companies=companies)
    return companies, product_terms, evidence, relationships


def extract_companies(text: str) -> list[CompanyMention]:
    counts: dict[str, int] = defaultdict(int)
    matched_texts: dict[str, str] = {}
    for match in _COMPANY_RE.finditer(text):
        raw = _normalize_company_name(match.group(1))
        if _looks_like_false_positive(raw):
            continue
        counts[raw] += 1
        matched_texts[raw] = match.group(1).strip()
    for name in _KNOWN_COMPANY_HINTS:
        hits = len(re.findall(rf"\b{re.escape(name)}\b", text, flags=re.I))
        if hits:
            canonical = _normalize_company_name(name)
            counts[canonical] += hits
            matched_texts[canonical] = name
    mentions = [
        CompanyMention(
            canonical_name=name,
            matched_text=matched_texts[name],
            confidence=min(0.95, 0.55 + counts[name] * 0.1),
        )
        for name in counts
    ]
    return sorted(mentions, key=lambda item: (-item.confidence, item.canonical_name))[:30]


def extract_product_terms(text: str) -> list[ProductTermMatch]:
    matches: dict[str, ProductTermMatch] = {}
    for canonical, (category, aliases) in PRODUCT_TERMS.items():
        candidates = [canonical, *aliases]
        for candidate in candidates:
            if re.search(rf"\b{re.escape(candidate)}s?\b", text, flags=re.I):
                confidence = 0.9 if candidate.lower() == canonical.lower() else 0.75
                matches[canonical] = ProductTermMatch(
                    term=canonical,
                    category=category,
                    matched_text=candidate,
                    confidence=confidence,
                )
                break
    return sorted(matches.values(), key=lambda item: (-item.confidence, item.term))


def extract_evidence(
    *,
    url: str,
    text: str,
    companies: list[CompanyMention],
    product_terms: list[ProductTermMatch],
) -> list[EvidenceCandidate]:
    """One EvidenceCandidate per sentence, with all matched companies/terms as lists.

    This matches the standalone scraper's evidence schema so both implementations
    write to the same SQLite format.
    """
    sentences = split_sentences(text)
    company_names = [c.canonical_name for c in companies]

    # Build a lookup: text_variant.lower() -> (canonical_term, category)
    term_variants: list[tuple[str, str, str]] = []  # (variant, term, category)
    for t in product_terms:
        term_variants.append((t.term.lower(), t.term, t.category))
        if t.matched_text.lower() != t.term.lower():
            term_variants.append((t.matched_text.lower(), t.term, t.category))

    evidence: list[EvidenceCandidate] = []
    seen: set[str] = set()

    for sentence in sentences:
        lower = sentence.lower()
        matched_companies = [name for name in company_names if name.lower() in lower]

        matched_terms: list[str] = []
        matched_categories: list[str] = []
        for variant, term, category in term_variants:
            if variant in lower:
                if term not in matched_terms:
                    matched_terms.append(term)
                if category not in matched_categories:
                    matched_categories.append(category)

        if not matched_companies and not matched_terms:
            continue

        key = sentence[:240]
        if key in seen:
            continue
        seen.add(key)

        evidence_type = (
            "company_product_signal"
            if matched_companies and matched_terms
            else "market_signal"
        )
        evidence.append(
            EvidenceCandidate(
                source_url=url,
                text_snippet=sentence[:1000],
                evidence_type=evidence_type,
                confidence=0.75 if matched_companies and matched_terms else 0.55,
                matched_companies=matched_companies,
                matched_product_categories=matched_categories,
                matched_terms=matched_terms,
            )
        )

    return evidence[:80]


def extract_relationships(text: str, companies: list[CompanyMention]) -> list[RelationshipCandidate]:
    if len(companies) < 2:
        return []
    company_pattern = "(?:" + "|".join(re.escape(c.canonical_name) for c in companies[:20]) + ")"
    output: list[RelationshipCandidate] = []
    seen: set[tuple[str, str, str, str]] = set()
    for sentence in split_sentences(text):
        for predicate, pattern_template in _RELATIONSHIP_PATTERNS:
            pattern = re.compile(pattern_template.pattern.format(company=company_pattern), pattern_template.flags)
            match = pattern.search(sentence)
            if not match:
                continue
            subject = _normalize_company_name(match.group("a"))
            obj = _normalize_company_name(match.group("b"))
            if subject == obj:
                continue
            key = (subject, predicate, obj, sentence[:240])
            if key in seen:
                continue
            seen.add(key)
            output.append(
                RelationshipCandidate(
                    subject_company=subject,
                    predicate=predicate,
                    object_company=obj,
                    text_snippet=sentence[:1000],
                    confidence=0.65,
                )
            )
    return output[:30]


def _normalize_company_name(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip(" ,.;:()[]{}\n\t"))
    value = value.replace("’", "'")
    if value.lower() == "dsm-firmenich":
        return "dsm-firmenich"
    return value


def _looks_like_false_positive(name: str) -> bool:
    false_tokens = {
        "Terms Of Use", "Privacy Policy", "Cookie Policy", "Read More",
        "All Rights Reserved", "Special Editions", "European Union",
        "United States", "South Africa", "New Zealand", "Latin America",
    }
    if name in false_tokens:
        return True
    if len(name.split()) > 7 or len(name) < 3:
        return True
    if any(token in name.lower() for token in ["newsletter", "cookie", "privacy"]):
        return True
    # Filter: if any word in the name is a known geographic token, skip it.
    # This catches patterns like "Atlanta, Georgia, AB" or "New York AB".
    name_lower = name.lower()
    if any(geo in name_lower for geo in _GEO_TOKENS):
        return True
    # Filter: name contains a period followed by a space + suffix (e.g. "Quantum Blue. AB")
    # — the period suggests it was split from a product name, not a company name.
    if re.search(r"\.\s+[A-Z]{2,}$", name):
        return True
    return False
