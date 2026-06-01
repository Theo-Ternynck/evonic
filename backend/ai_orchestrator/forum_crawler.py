"""
Industry news crawler for partner discovery.

Replaces the DuckDuckGo + OpenAI approach with:
  1. Direct seed-URL crawling from config/web_crawl_sources.yaml
  2. Pure-regex entity/evidence extraction (no LLM, no API keys needed)
  3. Keyword-relevance filtering so results stay query-specific

Public API is unchanged — source_discovery.py and partner_matching.py call
crawl_forums() exactly as before.
"""

from __future__ import annotations

import asyncio
import gzip
import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

import httpx
import yaml
from bs4 import BeautifulSoup

from ai_orchestrator.domain import SourceSite
from ai_orchestrator.webscraper.entity_extraction import (
    extract_companies,
    extract_evidence,
    extract_product_terms,
    extract_relationships,
)
from ai_orchestrator.webscraper.extractors import ArticleExtractor, normalize_url

logger = logging.getLogger(__name__)

_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "web_crawl_sources.yaml"
_USER_AGENT = "Evonik-PartnerIntel/0.2 (+local; no-AI crawl)"

_KEYWORD_MAP: dict[str, list[str]] = {
    "tributyrin": ["tributyrin", "butyrin", "butyric acid ester", "feed additive", "butyrate"],
    "phytogenic": ["phytogenic", "saponin", "plant extract", "eimeria", "phytomolecule"],
    "formic acid": ["formic acid", "organic acid", "feed preservative"],
    "chili": ["chili powder", "capsaicin", "paprika extract", "capsicum"],
}

_FOCUS_DOMAINS = ("allaboutfeed.net", "pigprogress.net", "agnavigator.com", "feednavigator.com")

_extractor = ArticleExtractor()


# ── Public helpers (unchanged API) ───────────────────────────────────────────

def get_search_keywords(product_name: str, spec: str = "") -> list[str]:
    """Return expanded keyword list for the product."""
    lower = product_name.lower()
    for key, keywords in _KEYWORD_MAP.items():
        if key in lower:
            return keywords
    words = [w for w in lower.split() if len(w) > 3]
    return list(dict.fromkeys(words + ["supplier", "producer"]))


def curated_sources(source_sites: Optional[List[SourceSite]] = None) -> List[Dict]:
    """Return prioritised source list for reporting/logging (no crawl logic here)."""
    sources: list[Dict] = []
    seen: set[str] = set()

    def _domain(url: str) -> str:
        return urlparse(url if "://" in url else f"https://{url}").hostname or ""

    if source_sites:
        for site in sorted(source_sites, key=lambda s: s.priority):
            domain = _domain(site.url).removeprefix("www.")
            if not domain or domain in seen:
                continue
            seen.add(domain)
            sources.append({"name": domain, "domain": domain, "url": site.url})
    else:
        for domain in _FOCUS_DOMAINS:
            sources.append({"name": domain, "domain": domain, "url": f"https://www.{domain}"})

    return sources


# ── Internal helpers ──────────────────────────────────────────────────────────

def _load_sources_config(max_sources: int) -> list[dict]:
    """Return source dicts from YAML config (up to max_sources enabled entries)."""
    if not _CONFIG_PATH.exists():
        logger.warning("Crawl config not found: %s", _CONFIG_PATH)
        return []
    try:
        payload = yaml.safe_load(_CONFIG_PATH.read_text(encoding="utf-8")) or {}
        result = []
        for row in payload.get("sources", []):
            if not row.get("enabled", True):
                continue
            result.append(row)
            if len(result) >= max_sources:
                break
        return result
    except Exception as exc:
        logger.warning("Could not load crawl sources: %s", exc)
        return []


def _strip_ns(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


async def _urls_from_sitemap(
    client: httpx.AsyncClient,
    sitemap_urls: list[str],
    allowed_domains: list[str],
    max_urls: int = 30,
) -> list[str]:
    """Discover article URLs by parsing sitemap.xml (and sitemap index files)."""
    found: list[str] = []
    seen_sitemaps: set[str] = set()
    queue = list(sitemap_urls)

    while queue and len(found) < max_urls:
        sitemap_url = queue.pop(0)
        if sitemap_url in seen_sitemaps:
            continue
        seen_sitemaps.add(sitemap_url)
        try:
            r = await client.get(sitemap_url)
            if r.status_code >= 400:
                continue
            payload = r.content
            if sitemap_url.endswith(".gz") or payload[:2] == b"\x1f\x8b":
                try:
                    payload = gzip.decompress(payload)
                except OSError:
                    continue
            root = ET.fromstring(payload)
        except Exception as exc:
            logger.warning("Sitemap error %s: %s", sitemap_url, exc)
            continue

        root_tag = _strip_ns(root.tag)
        is_index = root_tag == "sitemapindex"

        for elem in root.iter():
            if _strip_ns(elem.tag) != "loc" or not elem.text:
                continue
            loc = elem.text.strip()
            lower = loc.lower()
            if is_index or lower.endswith(".xml") or lower.endswith(".xml.gz"):
                if loc not in seen_sitemaps:
                    queue.append(loc)
            else:
                domain = urlparse(loc).netloc.lower().removeprefix("www.")
                if any(domain == d.removeprefix("www.") for d in allowed_domains):
                    if not any(loc.lower().endswith(ext) for ext in (".jpg", ".png", ".pdf")):
                        found.append(loc)
                        if len(found) >= max_urls:
                            break

    return list(dict.fromkeys(found))


async def _fetch(client: httpx.AsyncClient, url: str) -> tuple[str, str]:
    """Fetch a URL and return (final_url, html). Returns ('', '') on error."""
    try:
        response = await client.get(url)
        if response.status_code >= 400:
            return "", ""
        return str(response.url), response.text
    except Exception as exc:
        logger.warning("fetch failed for %s: %s", url, exc)
        return "", ""


def _article_links_from_html(html: str, base_url: str, allowed_domains: list[str]) -> list[str]:
    """Extract article-like internal links from a page."""
    soup = BeautifulSoup(html, "lxml")
    links: list[str] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        raw = a["href"].strip()
        if not raw or raw.startswith("#") or raw.startswith("mailto:"):
            continue
        url = normalize_url(raw, base_url)
        parsed = urlparse(url)
        domain = parsed.netloc.lower().removeprefix("www.")
        if not any(domain == d.removeprefix("www.") for d in allowed_domains):
            continue
        path = parsed.path.lower().rstrip("/")
        # Skip obvious non-articles
        if any(path.endswith(ext) for ext in (".jpg", ".png", ".pdf", ".css", ".js")):
            continue
        if any(part in path for part in ("/tag/", "/author/", "/login", "/newsletter", "/contact")):
            continue
        # Skip short paths (home page, single-depth category pages like /Business/ /Sectors/)
        # Article URLs typically have at least 2 path segments (e.g. /category/article-slug).
        segments = [s for s in path.split("/") if s]
        if len(segments) < 2:
            continue
        if url not in seen:
            seen.add(url)
            links.append(url)
    return links


def _relevance(text: str, keywords: list[str]) -> str:
    lower = text.lower()
    hits = sum(1 for kw in keywords if kw in lower)
    if hits >= 3:
        return "high"
    if hits >= 1:
        return "medium"
    return "low"


def _to_forum_dict(company_name: str, source_name: str, source_url: str,
                   keywords: list[str], text: str, relationships: list) -> dict:
    rel_dicts = [
        {
            "related_company": r.object_company,
            "relationship_type": r.predicate,
            "evidence": r.text_snippet[:200],
            "quality": "reported",
        }
        for r in relationships
        if r.subject_company.lower() == company_name.lower()
    ]
    return {
        "company_name": company_name,
        "country": None,
        "source": "forum",
        "source_name": source_name,
        "source_url": source_url,
        "role_in_context": "unknown",
        "relationships": rel_dicts,
        "relevance": _relevance(text, keywords),
    }


# ── Main entry point ──────────────────────────────────────────────────────────

async def crawl_forums(
    product_name: str,
    spec: str,
    source_sites: Optional[List[SourceSite]] = None,
    max_sources: int = 3,
    max_pages_per_source: int = 5,
    llm_client=None,  # kept for API compatibility
) -> List[dict]:
    """Crawl industry news sites and extract company mentions via regex.

    Strategy:
      1. Discover article URLs from sitemap.xml (avoids JS-rendered listing pages)
      2. Fetch articles directly with httpx
      3. Extract companies + evidence with pure regex (no LLM, no API keys)
      4. Filter by keyword relevance to the user's query
    """
    keywords = get_search_keywords(product_name, spec)
    source_configs = _load_sources_config(max_sources)
    if not source_configs:
        logger.warning("No crawl sources configured — returning empty")
        return []

    all_results: list[dict] = []
    seen_companies: set[str] = set()

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=12.0,
        headers={"User-Agent": _USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
    ) as client:
        for row in source_configs:
            source_name = row.get("name", "unknown")
            base_url = row.get("base_url", "")
            sitemap_urls = [str(u) for u in row.get("sitemap_urls", [])]
            seed_urls = [str(u) for u in row.get("seed_urls", [])]
            allowed_domains = [str(d).lower().removeprefix("www.")
                               for d in row.get("allowed_domains", [])]
            if not allowed_domains and base_url:
                allowed_domains = [urlparse(base_url).netloc.lower().removeprefix("www.")]

            logger.info("ForumCrawler: crawling %s", source_name)

            # Step 1: discover article URLs via sitemap, pre-filtered by keyword
            candidate_urls: list[str] = []
            if sitemap_urls:
                all_sitemap_urls = await _urls_from_sitemap(
                    client, sitemap_urls, allowed_domains, max_urls=500
                )
                logger.info("ForumCrawler: sitemap → %d total URLs for %s", len(all_sitemap_urls), source_name)
                # Prefer URLs whose slug contains a query keyword
                slug_keywords = [kw.replace(" ", "-").replace("_", "-") for kw in keywords]
                keyword_matches = [
                    u for u in all_sitemap_urls
                    if any(kw in u.lower() for kw in slug_keywords)
                ]
                # Fill remainder with feed-additive-category URLs for broader coverage
                category_matches = [
                    u for u in all_sitemap_urls
                    if u not in keyword_matches and any(
                        cat in u.lower() for cat in ("feed-additive", "animal-feed", "animal-nutrition", "ingredient")
                    )
                ]
                candidate_urls = keyword_matches[:max_pages_per_source] + \
                    category_matches[:(max_pages_per_source - len(keyword_matches))]
                logger.info("ForumCrawler: %d keyword-matched + %d category URLs selected",
                            len(keyword_matches), len(candidate_urls) - len(keyword_matches))

            # Fall back to seed URLs if sitemap empty.
            # Since seed URLs are often listing/category pages (not articles),
            # follow one level of links to discover actual article URLs.
            if not candidate_urls and seed_urls:
                logger.info("ForumCrawler: no sitemap URLs, following links from %d seed URLs", len(seed_urls))
                discovered: list[str] = []
                for seed in seed_urls[:3]:
                    await asyncio.sleep(0.3)
                    _, seed_html = await _fetch(client, seed)
                    if seed_html:
                        links = _article_links_from_html(seed_html, seed, allowed_domains)
                        # Prefer keyword-matching links first
                        slug_keywords = [kw.replace(" ", "-").replace("_", "-") for kw in keywords]
                        kw_links = [l for l in links if any(kw in l.lower() for kw in slug_keywords)]
                        other_links = [l for l in links if l not in kw_links]
                        for link in kw_links + other_links:
                            if link not in discovered:
                                discovered.append(link)
                    if len(discovered) >= max_pages_per_source * 3:
                        break
                candidate_urls = discovered[:max_pages_per_source] if discovered else seed_urls[:max_pages_per_source]

            pages_crawled = 0
            for url in candidate_urls:
                if pages_crawled >= max_pages_per_source:
                    break

                logger.debug("ForumCrawler: fetching %s", url)
                await asyncio.sleep(0.3)  # light rate limiting
                final_url, html = await _fetch(client, url)
                if not html:
                    continue

                pages_crawled += 1
                article = _extractor.extract(html, final_url or url)
                text = article.clean_text

                if len(text) < 100:
                    continue

                companies = extract_companies(text)
                product_terms = extract_product_terms(text)
                evidence = extract_evidence(
                    url=final_url or url, text=text,
                    companies=companies, product_terms=product_terms,
                )
                relationships = extract_relationships(text=text, companies=companies)

                page_relevance = _relevance(text, keywords)

                # Is this URL already filtered to a relevant industry category?
                url_is_industry_relevant = any(
                    cat in (final_url or url).lower()
                    for cat in ("feed-additive", "animal-feed", "animal-nutrition",
                                "ingredient", "poultry", "piglet", "livestock", "aquafeed")
                )

                for company in companies:
                    name_key = company.canonical_name.lower().strip()
                    if not name_key or name_key in seen_companies:
                        continue
                    # Emit company if:
                    # - page relevance is medium/high (query keyword found in text), OR
                    # - URL is already in an industry-relevant category, OR
                    # - company appears alongside a product term in an evidence sentence
                    company_in_product_evidence = any(
                        company.canonical_name.lower() in ev.text_snippet.lower()
                        and ev.matched_terms
                        for ev in evidence
                    )
                    if page_relevance == "low" and not url_is_industry_relevant and not company_in_product_evidence:
                        continue
                    seen_companies.add(name_key)
                    all_results.append(
                        _to_forum_dict(
                            company_name=company.canonical_name,
                            source_name=source_name,
                            source_url=final_url or url,
                            keywords=keywords,
                            text=text,
                            relationships=relationships,
                        )
                    )

            logger.info("ForumCrawler: %s → %d companies total so far", source_name, len(all_results))

    return all_results
