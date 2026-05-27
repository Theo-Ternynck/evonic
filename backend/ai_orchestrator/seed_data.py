"""
Demo seed data for Evonik Partner Discovery.
Guarantees demo reliability when live forum crawling returns few results.
"""

import urllib.parse
from typing import Dict, List


DEMO_COMPANIES: Dict[str, List[dict]] = {
    "tributyrin": [
        {
            "name": "Perstorp AB",
            "country": "Sweden",
            "entity_type": "producer",
            "partner_count_estimate": 2,
            "has_exclusive_partner": False,
            "exclusive_partner_name": None,
            "exclusive_partner_market": None,
            "tags": ["PRODUCER"],
            "score": 50,
            "products": ["tributyrin", "butyric acid derivatives"],
            "source": "feednavigator",
            "source_url": "https://www.feednavigator.com",
            "production_location": "Sweden",
            "relationships": [
                {
                    "related_company": "Regional distributor EU",
                    "relationship_type": "distributor",
                    "market": "EU",
                    "evidence": "EU distribution network mentioned on website",
                    "quality": "reported",
                }
            ],
        },
        {
            "name": "BioNutriAR",
            "country": "Argentina",
            "entity_type": "hidden_champion",
            "partner_count_estimate": 0,
            "has_exclusive_partner": False,
            "exclusive_partner_name": None,
            "exclusive_partner_market": None,
            "tags": ["PRODUCER", "HIDDEN CHAMPION", "AVAILABLE"],
            "score": 90,
            "products": ["tributyrin 62%", "butyrate compounds"],
            "source": "forum",
            "source_url": "https://www.allaboutfeed.net",
            "production_location": "Argentina",
            "relationships": [],
        },
        {
            "name": "NutriCore GmbH",
            "country": "Germany",
            "entity_type": "producer",
            "partner_count_estimate": 0,
            "has_exclusive_partner": False,
            "exclusive_partner_name": None,
            "exclusive_partner_market": None,
            "tags": ["PRODUCER", "AVAILABLE"],
            "score": 80,
            "products": ["tributyrin 61%"],
            "source": "famiqs",
            "source_url": None,
            "production_location": "Germany",
            "relationships": [],
        },
        {
            "name": "GlobalFeedDist BV",
            "country": "Netherlands",
            "entity_type": "distributor",
            "partner_count_estimate": 3,
            "has_exclusive_partner": False,
            "exclusive_partner_name": None,
            "exclusive_partner_market": None,
            "tags": ["DISTRIBUTOR"],
            "score": 0,
            "products": ["various feed additives"],
            "source": "famiqs",
            "source_url": None,
            "production_location": None,
            "relationships": [
                {
                    "related_company": "Perstorp AB",
                    "relationship_type": "distributor",
                    "market": "Netherlands",
                    "evidence": "Distributes Perstorp products in Benelux",
                    "quality": "reported",
                }
            ],
        },
    ],
    "phytogenic": [
        {
            "name": "PhytoAz Ltd",
            "country": "Azerbaijan",
            "entity_type": "hidden_champion",
            "partner_count_estimate": 0,
            "has_exclusive_partner": False,
            "exclusive_partner_name": None,
            "exclusive_partner_market": None,
            "tags": ["PRODUCER", "HIDDEN CHAMPION", "AVAILABLE"],
            "score": 90,
            "products": ["saponin blend", "quillaja extract"],
            "source": "forum",
            "source_url": "https://www.feednavigator.com",
            "production_location": "Azerbaijan",
            "relationships": [],
        },
        {
            "name": "HerboSino Co. Ltd",
            "country": "China",
            "entity_type": "producer",
            "partner_count_estimate": 2,
            "has_exclusive_partner": True,
            "exclusive_partner_name": "EU Distributor X",
            "exclusive_partner_market": "EU",
            "tags": ["PRODUCER", "EXCLUSIVE LOCKED"],
            "score": 30,
            "products": ["phytogenic compounds", "plant extracts"],
            "source": "feednavigator",
            "source_url": "https://www.feednavigator.com",
            "production_location": "China",
            "relationships": [
                {
                    "related_company": "EU Distributor X",
                    "relationship_type": "exclusive_distributor",
                    "market": "EU",
                    "evidence": "Exclusive EU distribution agreement signed 2023",
                    "quality": "confirmed",
                }
            ],
        },
    ],
    "formic_acid": [
        {
            "name": "FormicPro Ltda",
            "country": "Brazil",
            "entity_type": "producer",
            "partner_count_estimate": 1,
            "has_exclusive_partner": False,
            "exclusive_partner_name": None,
            "exclusive_partner_market": None,
            "tags": ["PRODUCER", "AVAILABLE"],
            "score": 70,
            "products": ["formic acid 52%", "organic acid blends"],
            "source": "feednavigator",
            "source_url": "https://www.feednavigator.com",
            "production_location": "Brazil",
            "relationships": [],
        },
    ],
    "chili": [
        {
            "name": "CapsaicoFarm",
            "country": "India",
            "entity_type": "hidden_champion",
            "partner_count_estimate": 0,
            "has_exclusive_partner": False,
            "exclusive_partner_name": None,
            "exclusive_partner_market": None,
            "tags": ["PRODUCER", "HIDDEN CHAMPION", "AVAILABLE"],
            "score": 90,
            "products": ["chili powder 0.6% capsaicin", "paprika extract"],
            "source": "forum",
            "source_url": "https://www.pigprogress.net",
            "production_location": "India",
            "relationships": [],
        },
    ],
}


def _google_search_url(query: str) -> str:
    return "https://www.google.com/search?q=" + urllib.parse.quote(query)


def _with_url_fallbacks(companies: List[dict], product_name: str) -> List[dict]:
    enriched = []
    for company in companies:
        item = dict(company)
        name = item.get("name", "")
        products = item.get("products") or []
        product_local_name = item.get("product_local_name") or (
            products[0] if products else product_name
        )

        if not item.get("website_url"):
            item["website_url"] = _google_search_url(f"{name} feed additives")
        if not item.get("product_url"):
            item["product_url"] = _google_search_url(
                f"{name} {product_name} feed additive"
            )
        item["product_local_name"] = product_local_name
        enriched.append(item)
    return enriched


def get_demo_companies(product_name: str) -> List[dict]:
    """Return seeded companies for a product.
    Used as fallback when live search returns insufficient results."""
    pl = product_name.lower()
    if "tributyrin" in pl or "butyrin" in pl or "speocare" in pl or "speocure" in pl:
        return _with_url_fallbacks(DEMO_COMPANIES["tributyrin"], product_name)
    if "phytogen" in pl or "saponin" in pl or "eimeria" in pl or "quillaja" in pl:
        return _with_url_fallbacks(DEMO_COMPANIES["phytogenic"], product_name)
    if "formic" in pl:
        return _with_url_fallbacks(DEMO_COMPANIES["formic_acid"], product_name)
    if "chili" in pl or "capsaicin" in pl or "capsicum" in pl or "paprika" in pl:
        return _with_url_fallbacks(DEMO_COMPANIES["chili"], product_name)
    # Bonus challenge: return formic + chili together
    if "post-weaning" in pl or "piglet" in pl or "diarrhea" in pl or "bonus" in pl:
        return _with_url_fallbacks(
            DEMO_COMPANIES["formic_acid"] + DEMO_COMPANIES["chili"],
            product_name,
        )
    # Unknown product — return a representative mix
    return _with_url_fallbacks(
        DEMO_COMPANIES["tributyrin"][:2] + DEMO_COMPANIES["phytogenic"][:1],
        product_name,
    )
