"""
DataForSEO API Client.

Handles authentication and API requests to DataForSEO.
Extracted and adapted from Traductor-Space-Neon/priceseopilot.
"""

import os
import base64
import httpx
from typing import List, Optional

# Google Ads location codes for countries
LOCATION_CODES = {
    "ES": 2724,   # Spain
    "MX": 2484,   # Mexico
    "AR": 2032,   # Argentina
    "CO": 2170,   # Colombia
    "US": 2840,   # United States
    "GB": 2826,   # United Kingdom
    "DE": 2276,   # Germany
    "FR": 2250,   # France
    "IT": 2380,   # Italy
    "PT": 2620,   # Portugal
    "NL": 2528,   # Netherlands
    "BE": 2056,   # Belgium
    "AT": 2040,   # Austria
    "CH": 2756,   # Switzerland
    "IE": 2372,   # Ireland
    "PL": 2616,   # Poland
    "CZ": 2203,   # Czech Republic
    "SE": 2752,   # Sweden
    "DK": 2208,   # Denmark
    "NO": 2578,   # Norway
    "FI": 2246,   # Finland
    "GR": 2300,   # Greece
    "HU": 2348,   # Hungary
    "RO": 2642,   # Romania
    "BG": 2100,   # Bulgaria
    "HR": 2191,   # Croatia
    "SK": 2703,   # Slovakia
    "SI": 2705,   # Slovenia
    "LT": 2440,   # Lithuania
    "LV": 2428,   # Latvia
    "EE": 2233,   # Estonia
    "BR": 2076,   # Brazil
    "CL": 2152,   # Chile
    "PE": 2604,   # Peru
}

# Language codes mapping
LANGUAGE_CODES = {
    "ES": "es",
    "MX": "es",
    "AR": "es",
    "CO": "es",
    "US": "en",
    "GB": "en",
    "DE": "de",
    "FR": "fr",
    "IT": "it",
    "PT": "pt",
    "NL": "nl",
    "BE": "nl",
    "BR": "pt",
}


class DataForSEOClient:
    """Client for DataForSEO API integration."""

    BASE_URL = "https://api.dataforseo.com/v3"

    def __init__(
        self,
        login: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Initialize the DataForSEO client.

        Args:
            login: DataForSEO login (email). If not provided, reads from DATAFORSEO_LOGIN env.
            password: DataForSEO password. If not provided, reads from DATAFORSEO_PASSWORD env.
        """
        self.login = login or os.environ.get("DATAFORSEO_LOGIN")
        self.password = password or os.environ.get("DATAFORSEO_PASSWORD")

        if not self.login or not self.password:
            raise ValueError(
                "DataForSEO credentials required. Set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD "
                "environment variables or pass them directly."
            )

        credentials = f"{self.login}:{self.password}"
        self.auth_header = base64.b64encode(credentials.encode()).decode()

    def _get_headers(self) -> dict:
        """Get headers for API requests."""
        return {
            "Authorization": f"Basic {self.auth_header}",
            "Content-Type": "application/json"
        }

    def _get_location_code(self, country_code: str) -> int:
        """Get Google Ads location code from country code."""
        code = LOCATION_CODES.get(country_code.upper())
        if not code:
            raise ValueError(f"Unknown country code: {country_code}. Available: {list(LOCATION_CODES.keys())}")
        return code

    def _get_language_code(self, country_code: str) -> str:
        """Get language code from country code."""
        return LANGUAGE_CODES.get(country_code.upper(), "en")

    async def check_serp_position(
        self,
        keyword: str,
        domain: str,
        country_code: str = "ES",
        depth: int = 100
    ) -> dict:
        """
        Check the current ranking position for a domain on a specific keyword.

        Args:
            keyword: The search keyword
            domain: The domain to find in results
            country_code: Country code (ES, US, GB, etc.)
            depth: Number of results to check (default 100)

        Returns:
            Dict with position info or None if not found
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/serp/google/organic/live/regular",
                headers=self._get_headers(),
                json=[{
                    "keyword": keyword,
                    "location_code": location_code,
                    "language_code": language_code,
                    "depth": depth
                }],
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()

            result = {
                "keyword": keyword,
                "domain": domain,
                "country": country_code,
                "position": None,
                "url": None,
                "title": None,
                "total_results": 0,
                "serp_features": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_results"] = task_result.get("se_results_count", 0)

                            # Check SERP features
                            if task_result.get("item_types"):
                                result["serp_features"] = task_result["item_types"]

                            # Find our domain in organic results
                            items = task_result.get("items", [])
                            for item in items:
                                if item.get("type") == "organic":
                                    item_domain = item.get("domain", "")
                                    if domain.lower() in item_domain.lower():
                                        result["position"] = item.get("rank_absolute")
                                        result["url"] = item.get("url")
                                        result["title"] = item.get("title")
                                        break

            return result

    async def get_backlinks_summary(self, domain: str) -> dict:
        """
        Get backlink profile summary for a domain.

        Args:
            domain: The domain to analyze

        Returns:
            Dict with backlink metrics
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/backlinks/summary/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "internal_list_limit": 10,
                    "include_subdomains": True
                }],
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()

            result = {
                "domain": domain,
                "backlinks_total": 0,
                "referring_domains": 0,
                "domain_rank": 0,
                "broken_backlinks": 0,
                "referring_ips": 0,
                "referring_subnets": 0
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result.update({
                                "backlinks_total": task_result.get("backlinks", 0),
                                "referring_domains": task_result.get("referring_domains", 0),
                                "domain_rank": task_result.get("rank", 0),
                                "broken_backlinks": task_result.get("broken_backlinks", 0),
                                "referring_ips": task_result.get("referring_ips", 0),
                                "referring_subnets": task_result.get("referring_subnets", 0)
                            })

            return result

    async def find_competitors(self, domain: str, limit: int = 10) -> dict:
        """
        Find SEO competitors based on shared backlinks.

        Args:
            domain: The domain to find competitors for
            limit: Maximum number of competitors to return

        Returns:
            Dict with competitor list
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/backlinks/competitors/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "filters": ["dofollow", "=", True],
                    "limit": limit
                }],
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()

            result = {
                "domain": domain,
                "competitors": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                result["competitors"].append({
                                    "domain": item.get("target"),
                                    "avg_position": item.get("avg_position"),
                                    "sum_position": item.get("sum_position"),
                                    "intersections": item.get("intersections"),
                                    "competitor_relevance": item.get("competitor_relevance")
                                })

            return result

    async def research_keywords(
        self,
        keywords: List[str],
        country_code: str = "ES"
    ) -> dict:
        """
        Get search volume and metrics for keywords.

        Args:
            keywords: List of keywords to research
            country_code: Country code (ES, US, GB, etc.)

        Returns:
            Dict with keyword metrics
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/keywords_data/google_ads/search_volume/live",
                headers=self._get_headers(),
                json=[{
                    "keywords": keywords,
                    "language_code": language_code,
                    "location_code": location_code
                }],
                timeout=60.0
            )
            response.raise_for_status()
            data = response.json()

            result = {
                "country": country_code,
                "keywords": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["keywords"].append({
                                "keyword": task_result.get("keyword"),
                                "search_volume": task_result.get("search_volume"),
                                "competition": task_result.get("competition"),
                                "competition_index": task_result.get("competition_index"),
                                "cpc": task_result.get("cpc"),
                                "monthly_searches": task_result.get("monthly_searches", [])[-6:]  # Last 6 months
                            })

            return result

    async def get_domain_rank(self, domain: str) -> dict:
        """
        Get the Domain Rank for a specific domain.

        Args:
            domain: The domain to check

        Returns:
            Dict with domain rank info
        """
        # Domain rank comes from backlinks summary
        summary = await self.get_backlinks_summary(domain)
        return {
            "domain": domain,
            "domain_rank": summary.get("domain_rank", 0),
            "backlinks": summary.get("backlinks_total", 0),
            "referring_domains": summary.get("referring_domains", 0)
        }
