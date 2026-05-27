"""
Forum and trade-news crawler for partner discovery.

Searches industry forums in priority order, extracts company/relationship
signals via classify.py (OpenAI), and returns structured company dicts.

Patrick: "Forums are more valuable than Google — they contain relationship
signals that no official database has."
"""

import logging
import urllib.parse
from typing import List

import httpx
from bs4 import BeautifulSoup

from ai_orchestrator.classify import extract_companies_from_text, get_search_keywords

logger = logging.getLogger(__name__)

FORUM_SOURCES = [
    {"name": "AllAboutFeed",  "domain": "allaboutfeed.net"},
    {"name": "FeedNavigator", "domain": "feednavigator.com"},
    {"name": "PigProgress",   "domain": "pigprogress.net"},
    {"name": "PoultryWorld",  "domain": "poultryworld.net"},
    {"name": "WattAgNet",     "domain": "wattagnet.com"},
]

_USER_AGENT = "Mozilla/5.0 (compatible; EvonikResearch/1.0)"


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
) -> list:
    """Return up to 3 relevant URLs from a given domain via DuckDuckGo HTML search."""
    query = f"site:{domain} {product} {keywords[0]} supplier"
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
        links: list = []
        for a in soup.select("a.result__url, a.result__a"):
            href = a.get("href", "")
            if domain in href and href.startswith("http"):
                links.append(href)
            if len(links) >= 3:
                break

        if not links:
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if domain in href and href.startswith("http"):
                    links.append(href)
                if len(links) >= 3:
                    break

        return links[:3]

    except Exception as e:
        logger.warning("search_source failed for %s: %s", domain, e)
        return []


async def crawl_forums(
    product_name: str,
    spec: str,
    llm_client=None,  # kept for API compatibility, not used — classify.py handles LLM
) -> list:
    """Search industry forums and extract company/relationship data.

    Patrick: forums contain exclusive relationship signals that trade
    databases never capture.
    """
    keywords = get_search_keywords(product_name, spec)
    all_results: list = []
    seen_companies: set = set()

    for source in FORUM_SOURCES:
        try:
            urls = await search_source(source["domain"], product_name, keywords)
            for url in urls[:3]:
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
