"""
Forum and trade-news crawler for partner discovery.

Searches industry forums in priority order, extracts company/relationship
signals via classify.py (OpenAI), and returns structured company dicts.

Patrick: "Forums are more valuable than Google — they contain relationship
signals that no official database has."
"""

import logging
import urllib.parse
from typing import Dict, List, Optional, Set
from urllib.parse import parse_qs, urlparse

import httpx
from bs4 import BeautifulSoup

from ai_orchestrator.classify import extract_companies_from_text, get_search_keywords
from ai_orchestrator.domain import SourceSite

logger = logging.getLogger(__name__)

FORUM_SOURCES = [
    {"name": "AllAboutFeed",  "domain": "allaboutfeed.net"},
    {"name": "FeedNavigator", "domain": "feednavigator.com"},
    {"name": "PigProgress",   "domain": "pigprogress.net"},
    {"name": "PoultryWorld",  "domain": "poultryworld.net"},
    {"name": "WattAgNet",     "domain": "wattagnet.com"},
]

_USER_AGENT = "Mozilla/5.0 (compatible; EvonikResearch/1.0)"
_FOCUS_DOMAINS = ("allaboutfeed.net", "pigprogress.net", "feednavigator.com")


def _source_name(domain: str) -> str:
    return domain.replace("www.", "").split(".")[0].replace("-", " ").title()


def _domain(url: str) -> str:
    parsed = urlparse(url if "://" in url else f"https://{url}")
    return (parsed.hostname or "").removeprefix("www.")


def curated_sources(source_sites: Optional[List[SourceSite]] = None) -> List[Dict[str, str]]:
    if not source_sites:
        return FORUM_SOURCES

    sources = []
    seen = set()
    for site in source_sites:
        domain = _domain(site.url)
        if not domain or domain in seen:
            continue
        seen.add(domain)
        focus_rank = _FOCUS_DOMAINS.index(domain) if domain in _FOCUS_DOMAINS else 99
        priority = getattr(site, "priority", 100)
        sources.append({
            "name": _source_name(domain),
            "domain": domain,
            "url": site.url,
            "sector": site.sector or "",
            "region": site.region or "",
            "language": site.language or "",
            "sort_key": (priority, focus_rank, len(sources)),
        })
    sources.sort(key=lambda item: item["sort_key"])
    for source in sources:
        source.pop("sort_key", None)
    return sources


def _result_href(href: str) -> str:
    if not href:
        return ""
    if href.startswith("//"):
        href = f"https:{href}"
    parsed = urlparse(href)
    if "duckduckgo.com" in parsed.netloc or parsed.path.startswith("/l/"):
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        return urllib.parse.unquote(target)
    return href


async def fetch_page_text(url: str) -> str:
    """Fetch URL and return plain text with HTML stripped."""
    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            headers={"User-Agent": _USER_AGENT},
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)
    except Exception as e:
        logger.warning("fetch_page_text failed for %s: %s", url, e)
        return ""


async def search_source(
    domain: str,
    product: str,
    keywords: List[str],
    source_url: str = "",
) -> List:
    """Return up to 3 relevant URLs from a given domain via DuckDuckGo HTML search."""
    query_terms = " ".join(keywords[:3])
    query = f"site:{domain} {product} {query_terms} supplier manufacturer"
    encoded = urllib.parse.quote_plus(query)
    ddg_url = f"https://html.duckduckgo.com/html/?q={encoded}"

    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            headers={"User-Agent": _USER_AGENT},
            follow_redirects=True,
        ) as client:
            response = await client.get(ddg_url)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        links: List = []
        for a in soup.select("a.result__url, a.result__a"):
            href = _result_href(a.get("href", ""))
            if domain in href and href.startswith("http"):
                links.append(href)
            if len(links) >= 3:
                break

        if not links:
            for a in soup.find_all("a", href=True):
                href = _result_href(a["href"])
                if domain in href and href.startswith("http"):
                    links.append(href)
                if len(links) >= 3:
                    break

        unique_links = list(dict.fromkeys(links))
        if not unique_links and source_url:
            unique_links.append(source_url)
        return unique_links[:3]

    except Exception as e:
        logger.warning("search_source failed for %s: %s", domain, e)
        return []


async def crawl_forums(
    product_name: str,
    spec: str,
    source_sites: Optional[List[SourceSite]] = None,
    max_sources: int = 5,
    max_pages_per_source: int = 1,
    llm_client=None,  # kept for API compatibility, not used — classify.py handles LLM
) -> List:
    """Search industry forums and extract company/relationship data.

    Patrick: forums contain exclusive relationship signals that trade
    databases never capture.
    """
    keywords = get_search_keywords(product_name, spec)
    all_results: List = []
    seen_companies: Set = set()
    sources = curated_sources(source_sites)[:max_sources]

    for source in sources:
        try:
            print("ForumCrawler: searching", source["domain"])
            urls = await search_source(
                source["domain"],
                product_name,
                keywords,
                source.get("url", ""),
            )
            for url in urls[:max_pages_per_source]:
                print("ForumCrawler: fetching", url)
                text = await fetch_page_text(url)
                if len(text) < 100:
                    continue

                # classify.py handles the OpenAI call synchronously
                companies = extract_companies_from_text(
                    text=text,
                    product_name=product_name,
                    keywords=keywords,
                    source_url=url,
                )

                for company in companies:
                    name_key = company.get("company_name", "").lower().strip()
                    if name_key and name_key not in seen_companies:
                        seen_companies.add(name_key)
                        company["source"] = "forum"
                        company["source_name"] = source["name"]
                        company["source_url"] = url
                        all_results.append(company)

        except Exception as e:
            logger.warning("Forum crawl failed for %s: %s", source["name"], e)
            continue

    return all_results
