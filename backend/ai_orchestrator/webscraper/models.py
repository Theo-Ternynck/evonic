from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


@dataclass(frozen=True)
class CrawlSource:
    name: str
    base_url: str
    seed_urls: list[str]
    allowed_domains: list[str]
    source_type: str = "news"
    crawl_delay_seconds: float = 1.0
    max_pages_per_run: int = 50
    max_depth: int = 2
    obey_robots: bool = True
    enabled: bool = True
    sitemap_urls: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FetchedPage:
    requested_url: str
    final_url: str
    status_code: int
    content_type: str | None
    text: str
    fetched_at: str
    error: str | None = None


@dataclass
class ExtractedArticle:
    url: str
    canonical_url: str | None
    title: str | None
    meta_description: str | None
    author: str | None
    published_date: str | None
    section: str | None
    tags: list[str]
    clean_text: str
    summary: str | None
    is_article: bool
    is_premium: bool
    outgoing_links: list[str] = field(default_factory=list)
    raw_metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def word_count(self) -> int:
        return len([token for token in self.clean_text.split() if token.strip()])


@dataclass(frozen=True)
class CompanyMention:
    canonical_name: str
    matched_text: str
    confidence: float
    extraction_method: str = "regex_company_suffix"


@dataclass(frozen=True)
class ProductTermMatch:
    term: str
    category: str
    matched_text: str
    confidence: float
    extraction_method: str = "dictionary_keyword"


@dataclass
class EvidenceCandidate:
    """One evidence row per sentence — stores all matched companies/terms as lists.

    This schema mirrors the standalone scraper's evidence table so both scrapers
    can write to the same SQLite database.
    """
    source_url: str
    text_snippet: str
    evidence_type: str
    confidence: float
    matched_companies: list[str] = field(default_factory=list)
    matched_product_categories: list[str] = field(default_factory=list)
    matched_terms: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RelationshipCandidate:
    subject_company: str
    predicate: str
    object_company: str
    text_snippet: str
    confidence: float
    extraction_method: str = "regex_relationship"
