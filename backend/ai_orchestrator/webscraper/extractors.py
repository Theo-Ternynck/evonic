from __future__ import annotations

import json
import re
from html import unescape
from urllib.parse import urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup, Tag

from ai_orchestrator.webscraper.models import ExtractedArticle

_BLOCKED_EXTENSIONS = (
    ".7z",
    ".css",
    ".csv",
    ".doc",
    ".docx",
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".js",
    ".json",
    ".mp3",
    ".mp4",
    ".pdf",
    ".png",
    ".ppt",
    ".pptx",
    ".rar",
    ".svg",
    ".webp",
    ".xls",
    ".xlsx",
    ".zip",
)

_BOILERPLATE_SELECTORS = [
    "script",
    "style",
    "noscript",
    "svg",
    "iframe",
    "nav",
    "header",
    "footer",
    "form",
    "aside",
    "button",
    ".cookie",
    "#cookie",
    "[class*=cookie]",
    "[id*=cookie]",
    "[class*=newsletter]",
    "[id*=newsletter]",
    "[class*=advert]",
    "[id*=advert]",
    "[class*=social]",
    "[id*=social]",
]

_ARTICLE_HINT_RE = re.compile(
    r"/(article|news|analysis|interview|partner|home|category|sectors|archives|dossier)/",
    re.IGNORECASE,
)

_DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2}|\d{1,2}[-/]\d{1,2}[-/]20\d{2})\b")


class ArticleExtractor:
    """Extract article-like records from HTML with deterministic heuristics."""

    def extract(self, html: str, url: str) -> ExtractedArticle:
        soup = BeautifulSoup(html, "lxml")
        metadata = self._extract_metadata(soup)
        canonical_url = metadata.get("canonical_url") or normalize_url(url, url)
        title = metadata.get("title") or self._first_text(soup, ["h1", "title"])
        meta_description = metadata.get("description")
        author = metadata.get("author")
        published_date = metadata.get("published_date") or self._extract_date_from_text(soup.get_text(" "))
        section = metadata.get("section") or self._guess_section(url)
        tags = self._extract_tags(soup)
        links = self.extract_links(html, url)
        clean_soup = BeautifulSoup(html, "lxml")
        for selector in _BOILERPLATE_SELECTORS:
            for element in clean_soup.select(selector):
                element.decompose()
        best_node = self._find_best_article_node(clean_soup)
        clean_text = self._node_to_text(best_node or clean_soup)
        summary = self._summary(clean_text)
        is_article = self._is_article(url, clean_text, title, best_node)
        is_premium = self._is_premium(soup)
        return ExtractedArticle(
            url=normalize_url(url, url),
            canonical_url=canonical_url,
            title=title,
            meta_description=meta_description,
            author=author,
            published_date=published_date,
            section=section,
            tags=tags,
            clean_text=clean_text,
            summary=summary,
            is_article=is_article,
            is_premium=is_premium,
            outgoing_links=links,
            raw_metadata=metadata,
        )

    def extract_links(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        links: list[str] = []
        seen: set[str] = set()
        for anchor in soup.find_all("a", href=True):
            href = str(anchor.get("href", "")).strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            normalized = normalize_url(href, base_url)
            if not normalized or normalized in seen:
                continue
            parsed = urlparse(normalized)
            if parsed.path.lower().endswith(_BLOCKED_EXTENSIONS):
                continue
            if parsed.scheme not in {"http", "https"}:
                continue
            links.append(normalized)
            seen.add(normalized)
        return links

    def _extract_metadata(self, soup: BeautifulSoup) -> dict[str, str]:
        data: dict[str, str] = {}
        canonical = soup.find("link", rel=lambda value: value and "canonical" in value)
        if canonical and canonical.get("href"):
            data["canonical_url"] = str(canonical["href"]).strip()
        meta_fields = {
            "title": ["og:title", "twitter:title"],
            "description": ["description", "og:description", "twitter:description"],
            "author": ["author", "article:author"],
            "published_date": [
                "article:published_time",
                "publish_date",
                "date",
                "datePublished",
                "dc.date",
                "DC.date.issued",
            ],
            "section": ["article:section"],
        }
        for output_key, names in meta_fields.items():
            for name in names:
                tag = soup.find("meta", attrs={"property": name}) or soup.find(
                    "meta", attrs={"name": name}
                ) or soup.find("meta", attrs={"itemprop": name})
                if tag and tag.get("content"):
                    data[output_key] = _clean_string(str(tag["content"]))
                    break
        if "published_date" not in data:
            time_tag = soup.find("time", datetime=True)
            if time_tag:
                data["published_date"] = _clean_string(str(time_tag.get("datetime")))
        self._extract_json_ld(soup, data)
        return data

    def _extract_json_ld(self, soup: BeautifulSoup, data: dict[str, str]) -> None:
        for script in soup.find_all("script", type="application/ld+json"):
            raw = script.string or script.get_text(" ")
            if not raw.strip():
                continue
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                continue
            items = parsed if isinstance(parsed, list) else [parsed]
            for item in items:
                if not isinstance(item, dict):
                    continue
                graph = item.get("@graph")
                if isinstance(graph, list):
                    items.extend([node for node in graph if isinstance(node, dict)])
                kind = str(item.get("@type", "")).lower()
                if not any(token in kind for token in ["article", "newsarticle", "blogposting"]):
                    continue
                if item.get("headline") and "title" not in data:
                    data["title"] = _clean_string(str(item["headline"]))
                if item.get("description") and "description" not in data:
                    data["description"] = _clean_string(str(item["description"]))
                if item.get("datePublished") and "published_date" not in data:
                    data["published_date"] = _clean_string(str(item["datePublished"]))
                author = item.get("author")
                if author and "author" not in data:
                    if isinstance(author, dict):
                        data["author"] = _clean_string(str(author.get("name", "")))
                    elif isinstance(author, list) and author:
                        first = author[0]
                        if isinstance(first, dict):
                            data["author"] = _clean_string(str(first.get("name", "")))

    def _find_best_article_node(self, soup: BeautifulSoup) -> Tag | None:
        candidates: list[Tag] = []
        for selector in [
            "article",
            "main",
            "[class*=article]",
            "[class*=content]",
            "[class*=post]",
            "[class*=entry]",
            "[id*=article]",
            "[id*=content]",
        ]:
            candidates.extend([item for item in soup.select(selector) if isinstance(item, Tag)])
        if not candidates and soup.body:
            candidates.append(soup.body)
        best: tuple[int, Tag] | None = None
        for node in candidates:
            text = self._node_to_text(node)
            paragraph_count = len(node.find_all("p"))
            link_text_len = sum(len(anchor.get_text(" ", strip=True)) for anchor in node.find_all("a"))
            text_len = len(text)
            score = text_len + (paragraph_count * 100) - min(link_text_len, text_len)
            if best is None or score > best[0]:
                best = (score, node)
        return best[1] if best else None

    def _node_to_text(self, node: Tag | BeautifulSoup) -> str:
        chunks: list[str] = []
        for element in node.find_all(["h1", "h2", "h3", "p", "li", "blockquote"]):
            text = _clean_string(element.get_text(" ", strip=True))
            if len(text) >= 25 or element.name in {"h1", "h2", "h3"}:
                chunks.append(text)
        if not chunks:
            chunks = [_clean_string(node.get_text(" ", strip=True))]
        return "\n".join(_dedupe_preserve_order(chunks)).strip()

    def _extract_tags(self, soup: BeautifulSoup) -> list[str]:
        tags: list[str] = []
        for rel in ["tag", "category"]:
            for item in soup.find_all("a", rel=lambda value: value and rel in value):
                text = _clean_string(item.get_text(" ", strip=True))
                if text:
                    tags.append(text)
        for meta_name in ["keywords", "news_keywords", "article:tag"]:
            tag = soup.find("meta", attrs={"name": meta_name}) or soup.find(
                "meta", attrs={"property": meta_name}
            )
            if tag and tag.get("content"):
                tags.extend(_clean_string(str(tag["content"])).split(","))
        return _dedupe_preserve_order([tag.strip() for tag in tags if tag.strip()])[:20]

    def _is_article(self, url: str, clean_text: str, title: str | None, node: Tag | None) -> bool:
        word_count = len(clean_text.split())
        if word_count < 50:
            return False
        if node and node.name == "article":
            return True
        if title and _ARTICLE_HINT_RE.search(url):
            return True
        paragraph_count = len(node.find_all("p")) if node else 0
        return paragraph_count >= 3 and word_count >= 150

    def _is_premium(self, soup: BeautifulSoup) -> bool:
        text = soup.get_text(" ", strip=True).lower()
        class_text = " ".join(
            " ".join(value) if isinstance(value, list) else str(value)
            for value in [tag.get("class", "") for tag in soup.find_all(True)]
        ).lower()
        return "premium" in text[:3000] or "premium" in class_text

    def _summary(self, clean_text: str) -> str | None:
        sentences = split_sentences(clean_text)
        if not sentences:
            return None
        return " ".join(sentences[:2])[:500]

    def _first_text(self, soup: BeautifulSoup, selectors: list[str]) -> str | None:
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                text = _clean_string(element.get_text(" ", strip=True))
                if text:
                    return text
        return None

    def _extract_date_from_text(self, text: str) -> str | None:
        match = _DATE_RE.search(text)
        return match.group(1) if match else None

    def _guess_section(self, url: str) -> str | None:
        path_parts = [part for part in urlparse(url).path.split("/") if part]
        for marker in ["category", "sectors", "dossier"]:
            if marker in [part.lower() for part in path_parts]:
                index = [part.lower() for part in path_parts].index(marker)
                if len(path_parts) > index + 1:
                    return path_parts[index + 1].replace("-", " ")
        return None


def normalize_url(href: str, base_url: str) -> str:
    joined = urljoin(base_url, unescape(href.strip()))
    parsed = urlparse(joined)
    scheme = parsed.scheme.lower() or "https"
    netloc = parsed.netloc.lower()
    # Remove fragments and common tracking params. Keep normal query params because
    # some archives use them for pagination.
    query_parts = []
    for part in parsed.query.split("&") if parsed.query else []:
        key = part.split("=", 1)[0].lower()
        if key.startswith("utm_") or key in {"fbclid", "gclid", "mc_cid", "mc_eid"}:
            continue
        query_parts.append(part)
    path = re.sub(r"/{2,}", "/", parsed.path or "/")
    if path != "/":
        path = path.rstrip("/") + "/"
    return urlunparse((scheme, netloc, path, "", "&".join(query_parts), ""))


def split_sentences(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", normalized)
    return [part.strip() for part in parts if len(part.strip()) > 15]


def _clean_string(value: str) -> str:
    return re.sub(r"\s+", " ", unescape(value)).strip()


def _dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in values:
        key = value.lower()
        if key in seen:
            continue
        seen.add(key)
        output.append(value)
    return output
