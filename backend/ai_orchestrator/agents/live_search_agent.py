import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from pydantic import ValidationError

from ai_orchestrator.agents.base import AgentContext, BaseAgent
from ai_orchestrator.config import get_settings
from ai_orchestrator.domain import AgentResult, CompanyProfile, ScenarioRequest

logger = logging.getLogger(__name__)

_RESULT_CACHE: Dict[str, List[CompanyProfile]] = {}

COUNTRY_COORDINATES: Dict[str, Tuple[float, float]] = {
    "Argentina": (-38.4161, -63.6167),
    "Australia": (-25.2744, 133.7751),
    "Austria": (47.5162, 14.5501),
    "Belgium": (50.5039, 4.4699),
    "Brazil": (-14.2350, -51.9253),
    "Bulgaria": (42.7339, 25.4858),
    "Canada": (56.1304, -106.3468),
    "Chile": (-35.6751, -71.5430),
    "China": (35.8617, 104.1954),
    "Colombia": (4.5709, -74.2973),
    "Czech Republic": (49.8175, 15.4730),
    "Denmark": (56.2639, 9.5018),
    "Egypt": (26.8206, 30.8025),
    "Finland": (61.9241, 25.7482),
    "France": (46.2276, 2.2137),
    "Germany": (51.1657, 10.4515),
    "Greece": (39.0742, 21.8243),
    "Hungary": (47.1625, 19.5033),
    "India": (20.5937, 78.9629),
    "Indonesia": (-0.7893, 113.9213),
    "Ireland": (53.1424, -7.6921),
    "Israel": (31.0461, 34.8516),
    "Italy": (41.8719, 12.5674),
    "Japan": (36.2048, 138.2529),
    "Malaysia": (4.2105, 101.9758),
    "Mexico": (23.6345, -102.5528),
    "Netherlands": (52.1326, 5.2913),
    "New Zealand": (-40.9006, 174.8860),
    "Norway": (60.4720, 8.4689),
    "Poland": (51.9194, 19.1451),
    "Portugal": (39.3999, -8.2245),
    "Romania": (45.9432, 24.9668),
    "Russia": (61.5240, 105.3188),
    "Saudi Arabia": (23.8859, 45.0792),
    "Singapore": (1.3521, 103.8198),
    "South Africa": (-30.5595, 22.9375),
    "South Korea": (35.9078, 127.7669),
    "Spain": (40.4637, -3.7492),
    "Sweden": (60.1282, 18.6435),
    "Switzerland": (46.8182, 8.2275),
    "Thailand": (15.8700, 100.9925),
    "Turkey": (38.9637, 35.2433),
    "Ukraine": (48.3794, 31.1656),
    "United Arab Emirates": (23.4241, 53.8478),
    "United Kingdom": (55.3781, -3.4360),
    "United States": (37.0902, -95.7129),
    "Vietnam": (14.0583, 108.2772),
}

COUNTRY_ALIASES = {
    "usa": "United States",
    "us": "United States",
    "u.s.": "United States",
    "u.s.a.": "United States",
    "united states of america": "United States",
    "uk": "United Kingdom",
    "u.k.": "United Kingdom",
    "south korea": "South Korea",
    "korea": "South Korea",
    "russian federation": "Russia",
    "uae": "United Arab Emirates",
}


def _cache_key(product_need: str) -> str:
    return " ".join(product_need.casefold().split())


def _json_from_text(text: str) -> Any:
    cleaned = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\[.*\]", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def _country_coordinates(country: str) -> Optional[Tuple[str, float, float]]:
    normalized = COUNTRY_ALIASES.get(country.strip().casefold(), country.strip())
    coords = COUNTRY_COORDINATES.get(normalized)
    if not coords:
        return None
    return normalized, coords[0], coords[1]


def _valid_https_url(value: Any) -> bool:
    return isinstance(value, str) and value.startswith("https://")


def _score(partnership_count: int) -> int:
    return max(10, min(100, 100 - partnership_count * 10))


class LiveSearchAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("live_search")

    async def run(self, scenario: ScenarioRequest, context: AgentContext) -> AgentResult:
        target_markets = [m.country_or_region for m in scenario.target_markets]
        profiles = self.search(scenario.product_need, target_markets)
        context["live_search_profiles"] = profiles
        return self.result(
            status="completed" if profiles else "partial",
            result={
                "product_need": scenario.product_need,
                "target_markets": target_markets,
                "companies": [profile.model_dump(mode="json") for profile in profiles],
                "count": len(profiles),
            },
            confidence=0.75 if profiles else 0.35,
            risks=[] if profiles else ["No validated live company profiles returned."],
            next_actions=[] if profiles else ["Retry with a narrower product specification."],
        )

    def search(self, product_need: str, target_markets: List[str]) -> List[CompanyProfile]:
        print("LiveSearchAgent: starting search for", product_need, flush=True)
        key = _cache_key(product_need)
        if key in _RESULT_CACHE:
            print("LiveSearchAgent: done", flush=True)
            return _RESULT_CACHE[key]

        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("LLM_API_KEY or OPENAI_API_KEY is not configured.")

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("openai is not installed. Run: pip install openai") from exc

        client = (
            OpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_api_base_url,
                timeout=25.0,
                max_retries=0,
            )
            if settings.openai_api_base_url
            else OpenAI(api_key=settings.openai_api_key, timeout=25.0, max_retries=0)
        )
        print("LiveSearchAgent: calling OpenAI API...", flush=True)
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a specialty feed additives industry expert. "
                        "Return only valid JSON, no markdown."
                    ),
                },
                {
                    "role": "user",
                    "content": self._prompt(product_need, target_markets),
                },
            ],
            temperature=0.1,
            max_tokens=6000,
        )

        print("LiveSearchAgent: OpenAI responded, parsing results...", flush=True)
        raw_text = response.choices[0].message.content or "[]"
        data = _json_from_text(raw_text)
        if not isinstance(data, list):
            raise ValueError("OpenAI response must be a JSON array.")

        results = self._profiles_from_response(data)
        print("LiveSearchAgent: validated", len(results), "companies", flush=True)
        print("LiveSearchAgent: done", flush=True)
        _RESULT_CACHE[key] = results
        return results

    def _profiles_from_response(self, rows: List[Any]) -> List[CompanyProfile]:
        profiles: List[CompanyProfile] = []
        seen: set = set()

        for row in rows:
            if not isinstance(row, dict):
                continue
            if not _valid_https_url(row.get("website_url")):
                continue
            if not _valid_https_url(row.get("product_url")):
                continue

            country_data = _country_coordinates(str(row.get("country", "")))
            if not country_data:
                continue
            country, lat, lng = country_data

            company_name = str(row.get("company_name", "")).strip()
            if not company_name:
                continue
            dedupe_key = company_name.casefold()
            if dedupe_key in seen:
                continue

            partnership_count = int(row.get("partnership_count") or 0)
            partnership_count = max(0, min(10, partnership_count))

            try:
                profile = CompanyProfile(
                    company_name=company_name,
                    country=country,
                    website_url=row["website_url"],
                    product_local_name=str(row.get("product_local_name", "")).strip(),
                    product_url=row["product_url"],
                    company_type=str(row.get("company_type", "producer")).strip(),
                    partnership_count=partnership_count,
                    available_for_partnership=bool(row.get("available_for_partnership")),
                    production_capacity_tons_year=row.get("production_capacity_tons_year"),
                    markets_active=[
                        str(market).strip()
                        for market in row.get("markets_active", [])
                        if str(market).strip()
                    ],
                    lat=lat,
                    lng=lng,
                    score=_score(partnership_count),
                    exclusivity_candidate=partnership_count <= 2,
                )
            except (TypeError, ValueError, ValidationError) as exc:
                logger.debug("Skipping invalid live search company row: %s", exc)
                continue

            profiles.append(profile)
            seen.add(dedupe_key)

        return profiles

    def _prompt(self, product_need: str, target_markets: List[str]) -> str:
        markets = ", ".join(target_markets) if target_markets else "US, EU, India, South Africa"
        return (
            f"Find 25 real companies that manufacture or supply {product_need}. "
            f"Prioritize companies active in these markets: {markets}. "
            "For each company return:\n"
            "- company_name (string)\n"
            "- country (string, full country name)\n"
            "- website_url (string, must be a real verifiable URL starting with https://)\n"
            "- product_local_name "
            "(string, what this company calls this compound on their website)\n"
            "- product_url (string, direct URL to the product page on their website)\n"
            "- company_type (string: one of producer, distributor, hidden_champion)\n"
            "- partnership_count "
            "(integer, estimated number of known distribution partnerships, 0-10)\n"
            "- available_for_partnership (boolean)\n"
            "- production_capacity_tons_year (integer or null)\n"
            "- markets_active (list of strings, countries or regions where they sell)\n"
            "Return as JSON array. Only include companies you are confident exist."
        )
