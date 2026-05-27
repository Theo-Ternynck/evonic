"""
Entity classification and graph utilities for partner discovery.

LLM client: openai.OpenAI (synchronous)
Prompt templates: backend/ai_orchestrator/prompts/classify_entity.txt
"""

import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional

from ai_orchestrator.config import get_settings

logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


_KEYWORD_MAP: dict = {
    "tributyrin": ["tributyrin", "butyrin", "butyric acid ester", "feed additive", "butyrate"],
    "phytogenic": ["phytogenic", "saponin", "plant extract", "eimeria", "phytomolecule"],
    "formic acid": ["formic acid", "organic acid", "feed preservative"],
    "chili": ["chili powder", "capsaicin", "paprika extract", "capsicum"],
}


def get_search_keywords(product_name: str, spec: str = "") -> list:
    """Return expanded keyword list for the product."""
    product_lower = product_name.lower()
    for key, keywords in _KEYWORD_MAP.items():
        if key in product_lower:
            return keywords
    words = [w for w in product_lower.split() if len(w) > 3]
    return list(dict.fromkeys(words + ["supplier", "producer"]))


def load_prompt(filename: str) -> str:
    """Load a prompt template from the prompts directory."""
    path = _PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Prompt template not found: {path}. "
            f"Expected files in {_PROMPTS_DIR}"
        )
    return path.read_text(encoding="utf-8")


def _get_client():
    """Return a cached OpenAI client using the project settings."""
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("openai not installed. Run: pip install openai") from exc

    api_key = get_settings().openai_api_key
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY not set. "
            "Add it to backend/.env or export OPENAI_API_KEY=sk-..."
        )
    base_url = get_settings().openai_api_base_url
    return OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)


def _candidate_api_keys() -> List[str]:
    """
    Return OpenAI API keys in priority order, de-duplicated.
    """
    settings = get_settings()
    keys: List[str] = []
    for key in (settings.openai_api_key, settings.openai_api_key_backup):
        if not key:
            continue
        clean = key.strip()
        if clean and clean not in keys:
            keys.append(clean)
    return keys


def _create_completion_with_key_fallback(
    *,
    model: str,
    messages: List[dict],
    max_tokens: int,
    temperature: float,
):
    """
    Call OpenAI chat completions and retry with backup key on auth failure.
    """
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("openai not installed. Run: pip install openai") from exc

    keys = _candidate_api_keys()
    if not keys:
        raise RuntimeError(
            "OPENAI_API_KEY not set. "
            "Add it to backend/.env or export OPENAI_API_KEY=sk-..."
        )

    last_exc: Optional[Exception] = None
    for idx, key in enumerate(keys):
        try:
            client = OpenAI(api_key=key, timeout=25.0, max_retries=0)
            return client.chat.completions.create(
                model=model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
        except Exception as exc:
            status_code = getattr(exc, "status_code", None)
            err_code = getattr(exc, "code", None)
            is_auth_error = (
                exc.__class__.__name__ == "AuthenticationError"
                or status_code == 401
                or err_code == "invalid_api_key"
            )
            has_next_key = idx < len(keys) - 1
            if is_auth_error and has_next_key:
                logger.warning(
                    "OpenAI auth failed for primary key, retrying with backup key."
                )
                last_exc = exc
                continue
            raise

    if last_exc:
        raise last_exc
    raise RuntimeError("OpenAI request failed and no usable API key remained.")


def _call_openai(prompt: str, system: str = "", max_tokens: int = 1000) -> str:
    """Synchronous OpenAI call. Returns raw response text."""
    model = get_settings().openai_model
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    response = _create_completion_with_key_fallback(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=0.1,
    )
    return response.choices[0].message.content or ""


def _parse_json_response(text: str) -> dict:
    """Parse JSON from LLM response. Strips markdown fences. Returns {} on failure."""
    cleaned = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()
    try:
        result = json.loads(cleaned)
        return result if isinstance(result, dict) else {}
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    logger.warning("Could not parse JSON from LLM response: %s", text[:200])
    return {}


def calculate_score(classification: dict) -> int:
    """Pure deterministic scoring — no LLM call."""
    score = 0
    entity_type = classification.get("entity_type", "unknown")

    if entity_type in ("producer", "hidden_champion"):
        score += 40
    elif entity_type == "toll_manufacturer":
        score += 30

    partner_count = classification.get("partner_count_estimate", 0)
    if partner_count == 0:
        score += 30
    elif partner_count == 1:
        score += 10

    tags = classification.get("tags", [])
    certs = classification.get("certifications", [])
    if any("FAMIQS" in s or "GMP" in s for s in tags + certs):
        score += 10

    if classification.get("has_exclusive_partner", False):
        score -= 20

    if entity_type in ("distributor", "trader"):
        score -= 30

    if classification.get("is_direct_competitor", False):
        score -= 50

    return max(0, score)


def classify_company(company, llm_client=None) -> object:
    """
    Classify a Company object using OpenAI and update its fields in place.

    Synchronous. The llm_client param is accepted for API compatibility
    but the internal call always uses the OpenAI client from settings.
    Returns the updated company.
    """
    try:
        template = load_prompt("classify_entity.txt")

        forum_mentions = " | ".join(
            e.quote_or_fact
            for e in (getattr(company, "evidence", []) or [])
            if "forum" in (getattr(e, "source_name", "") or "").lower()
        ) or "none"

        website_text = str(getattr(company, "website", "") or "not available")
        if len(website_text) > 500:
            website_text = website_text[:500] + "..."

        prompt = template.format(
            company_name=company.name,
            country=getattr(company, "country", "") or "unknown",
            cert_type=", ".join(getattr(company, "certifications", []) or []) or "none",
            website_text=website_text,
            forum_mentions=forum_mentions,
            relationships_text=" | ".join(getattr(company, "distributors", []) or []) or "none",
        )

        system = (
            "You are a specialist in the global animal nutrition and feed additives industry. "
            "Return only valid JSON. No markdown, no explanation."
        )
        response_text = _call_openai(prompt, system=system, max_tokens=1000)
        result = _parse_json_response(response_text)

        if not result:
            raise ValueError(f"Empty classification result for {company.name}")

        company.entity_type = result.get("entity_type", "unknown")
        company.entity_type_confidence = float(result.get("entity_type_confidence", 0.0))
        company.is_direct_competitor = bool(result.get("is_direct_competitor", False))
        company.is_direct_competitor_reason = result.get("is_direct_competitor_reason")
        company.partner_count_estimate = int(result.get("partner_count_estimate", 0))
        company.has_exclusive_partner = bool(result.get("has_exclusive_partner", False))
        company.exclusive_partner_name = result.get("exclusive_partner_name")
        company.exclusive_partner_market = result.get("exclusive_partner_market")
        company.partnership_available = bool(result.get("partnership_available", True))
        company.relationships = result.get("relationships", [])
        company.tags = result.get("tags", [])
        company.score = calculate_score(result)
        company.needs_human_review = bool(result.get("needs_human_review", False))
        company.needs_human_review_reason = result.get("needs_human_review_reason")

        logger.info(
            "Classified %s: type=%s score=%d tags=%s",
            company.name, company.entity_type, company.score, company.tags,
        )

    except Exception as e:
        logger.warning("Classification failed for %s: %s", company.name, e)
        company.entity_type = "unknown"
        company.score = 0
        company.tags = []
        company.needs_human_review = True
        company.needs_human_review_reason = f"Classification failed: {e}"

    return company


def build_graph_data(companies: list) -> dict:
    """Convert company list to graph JSON for the frontend renderer.
    Node size inversely proportional to partner_count — fewer = larger.
    This is the core visual logic Patrick asked for."""

    def slugify(name: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

    def as_str(value) -> Optional[str]:
        return str(value) if value is not None else None

    def website_url(company) -> Optional[str]:
        return as_str(
            getattr(company, "website_url", None)
            or getattr(company, "website", None)
        )

    nodes = []
    edges = []
    seen_edge_pairs: set = set()

    for company in companies:
        node_id = slugify(company.name)
        products = []
        for p in getattr(company, "products", [])[:3]:
            if hasattr(p, "category"):
                products.append(str(p.category))
            elif hasattr(p, "name"):
                products.append(str(p.name))
            else:
                products.append(str(p))

        nodes.append({
            "id": node_id,
            "label": company.name,
            "country": getattr(company, "country", "unknown") or "unknown",
            "type": getattr(company, "entity_type", "unknown"),
            "partner_count": getattr(company, "partner_count_estimate", 0),
            "available": getattr(company, "is_open_for_partnership", False),
            "score": getattr(company, "score", 0),
            "tags": getattr(company, "tags", []),
            "source": getattr(company, "source", "unknown"),
            "source_url": getattr(company, "source_url", None),
            "production_location": getattr(company, "production_location", None),
            "products": products,
            "lat": getattr(company, "lat", None),
            "lng": getattr(company, "lng", None),
            "website_url": website_url(company),
            "product_url": as_str(getattr(company, "product_url", None)),
            "product_local_name": getattr(company, "product_local_name", None),
            "exclusivity_candidate": getattr(company, "exclusivity_candidate", None),
            "production_capacity_tons_year": getattr(
                company,
                "production_capacity_tons_year",
                None,
            ),
        })

        for rel in getattr(company, "relationships", []):
            related = rel.get("related_company", "")
            if not related:
                continue
            target_id = slugify(related)
            edge_key = tuple(sorted([node_id, target_id]))
            if edge_key not in seen_edge_pairs:
                seen_edge_pairs.add(edge_key)
                edges.append({
                    "source": node_id,
                    "target": target_id,
                    "type": rel.get("relationship_type", "partner"),
                    "evidence": rel.get("evidence", ""),
                    "evidence_quality": rel.get("quality", "unknown"),
                })

    return {"nodes": nodes, "edges": edges}


def chat_with_agent(
    message: str,
    history: list,
    system_prompt: str = "",
) -> str:
    """
    Send a message to the partner discovery agent.
    Used by the /v1/chat endpoint.

    history format: [{"role": "user"|"assistant", "content": "..."}]
    Returns the agent's response text.
    """
    if not system_prompt:
        try:
            system_prompt = load_prompt("partner_discovery_agent.txt")
        except FileNotFoundError:
            system_prompt = "You are a partner discovery assistant for Evonik."

    model = get_settings().openai_model

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": message})

    response = _create_completion_with_key_fallback(
        model=model,
        messages=messages,
        max_tokens=2000,
        temperature=0.3,
    )
    return response.choices[0].message.content or ""


def extract_companies_from_text(
    text: str,
    product_name: str,
    keywords: list,
    source_url: str = "",
) -> list:
    """
    Extract company mentions and relationships from forum/news text.
    Called by forum_crawler.py for each page fetched.
    Returns list of company dicts.
    """
    try:
        template = load_prompt("forum_crawler.txt")
        prompt = template.format(
            product_name=product_name,
            search_keywords=", ".join(keywords),
        )
        full_prompt = f"{prompt}\n\nSOURCE TEXT (from {source_url}):\n{text[:3000]}"

        system = (
            "You are a research analyst for the animal nutrition industry. "
            "Extract company and relationship data. Return only a JSON array."
        )
        response_text = _call_openai(full_prompt, system=system, max_tokens=2000)

        cleaned = re.sub(r"```(?:json)?\s*", "", response_text).replace("```", "").strip()
        result = json.loads(cleaned)

        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            return [result]
        return []

    except Exception as e:
        logger.warning("Forum extraction failed for %s: %s", source_url, e)
        return []


def build_scenarios_with_llm(params: dict) -> str:
    """
    Generate supply chain scenarios using the scenario_builder prompt.
    Returns raw LLM response text.
    """
    template = load_prompt("scenario_builder.txt")

    markets = params.get("target_markets", [])
    markets_str = ", ".join(
        f"{m.get('country_or_region', '?')} {m.get('tons_per_year', '?')}t/year"
        for m in markets
    ) if markets else "US 1000t, EU 500t, India 500t, South Africa 100t"

    specs = params.get("specifications", [])

    prompt = template.format(
        product_name=params.get("product_need", "feed additive"),
        product_spec=specs[0] if specs else "",
        company_name=params.get("selected_company", "selected supplier"),
        supplier_country=params.get("supplier_country", "unknown"),
        production_location=params.get("production_location", "unknown"),
        markets_with_volumes=markets_str,
        priority=params.get("priority", "lowest_cost"),
        own_assets=params.get("own_assets", "unknown"),
        hs_code=params.get("hs_code", "to be determined"),
    )

    system = (
        "You are a supply chain specialist for global specialty feed additives. "
        "Build practical, assumption-explicit supply chain scenarios."
    )
    return _call_openai(prompt, system=system, max_tokens=2500)


def build_regulatory_briefing(params: dict) -> str:
    """
    Generate a regulatory briefing package.
    Returns structured text for display/export.
    """
    template = load_prompt("regulatory_briefing.txt")

    markets = params.get("target_markets", [])
    markets_str = ", ".join(
        m.get("country_or_region", "?") for m in markets
    ) if markets else "EU, USA, India, South Africa"

    specs = params.get("specifications", [])

    prompt = template.format(
        company_name=params.get("company_name", "unknown"),
        company_country=params.get("company_country", "unknown"),
        product_name=params.get("product_need", "unknown"),
        product_spec=specs[0] if specs else "",
        hs_code=params.get("hs_code", "to be determined"),
        target_markets=markets_str,
        production_location=params.get("production_location", "unknown"),
    )

    system = (
        "You are a regulatory intelligence specialist for animal nutrition products. "
        "Create thorough briefing packages for regulatory/quality teams."
    )
    return _call_openai(prompt, system=system, max_tokens=3000)
