"""
DataForSEO API Client.

Handles authentication and API requests to DataForSEO.
Expanded to include DataForSEO Labs, OnPage, Content Analysis, and advanced Backlinks APIs.

Version: 2.0.0
"""

import os
import base64
import asyncio
import httpx
from typing import List, Optional, Any
from functools import wraps


# Custom Exceptions
class DataForSEOError(Exception):
    """Base exception for DataForSEO API errors."""
    pass


class QuotaExceededError(DataForSEOError):
    """Raised when API quota is exceeded."""
    pass


class InvalidCredentialsError(DataForSEOError):
    """Raised when credentials are invalid."""
    pass


class APINotAvailableError(DataForSEOError):
    """Raised when an API is not available in the subscription."""
    pass


def retry_on_error(max_attempts: int = 3, backoff_factor: float = 1.0):
    """Decorator to retry async functions on transient errors."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except httpx.HTTPStatusError as e:
                    # Don't retry on client errors (4xx) except 429 (rate limit)
                    if 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                        raise
                    last_exception = e
                    if attempt < max_attempts - 1:
                        wait_time = backoff_factor * (2 ** attempt)
                        await asyncio.sleep(wait_time)
                except (httpx.ConnectError, httpx.ReadTimeout) as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        wait_time = backoff_factor * (2 ** attempt)
                        await asyncio.sleep(wait_time)
            raise last_exception
        return wrapper
    return decorator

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

    # ==========================================
    # DataForSEO Labs API - Keyword Research
    # ==========================================

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_keyword_difficulty(
        self,
        keywords: List[str],
        country_code: str = "ES"
    ) -> dict:
        """
        Get keyword difficulty scores for a list of keywords.

        Args:
            keywords: List of keywords to analyze
            country_code: Country code (ES, US, GB, etc.)

        Returns:
            Dict with keyword difficulty data
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/bulk_keyword_difficulty/live",
                headers=self._get_headers(),
                json=[{
                    "keywords": keywords,
                    "location_code": location_code,
                    "language_code": language_code
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "country": country_code,
                "keywords": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                result["keywords"].append({
                                    "keyword": item.get("keyword"),
                                    "keyword_difficulty": item.get("keyword_difficulty"),
                                    "search_volume": item.get("search_volume"),
                                    "competition_level": item.get("competition_level")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_keyword_suggestions(
        self,
        seed_keyword: str,
        country_code: str = "ES",
        limit: int = 50
    ) -> dict:
        """
        Get keyword suggestions based on a seed keyword.

        Args:
            seed_keyword: The seed keyword to get suggestions for
            country_code: Country code (ES, US, GB, etc.)
            limit: Maximum number of suggestions (default 50)

        Returns:
            Dict with suggested keywords
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/keyword_suggestions/live",
                headers=self._get_headers(),
                json=[{
                    "keyword": seed_keyword,
                    "location_code": location_code,
                    "language_code": language_code,
                    "include_serp_info": True,
                    "include_seed_keyword": True,
                    "limit": limit
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "seed_keyword": seed_keyword,
                "country": country_code,
                "suggestions": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                result["suggestions"].append({
                                    "keyword": item.get("keyword"),
                                    "search_volume": item.get("keyword_info", {}).get("search_volume"),
                                    "competition": item.get("keyword_info", {}).get("competition"),
                                    "cpc": item.get("keyword_info", {}).get("cpc"),
                                    "keyword_difficulty": item.get("keyword_properties", {}).get("keyword_difficulty")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_search_intent(
        self,
        keywords: List[str],
        country_code: str = "ES"
    ) -> dict:
        """
        Classify the search intent of keywords.

        Args:
            keywords: List of keywords to classify
            country_code: Country code (ES, US, GB, etc.)

        Returns:
            Dict with search intent classification
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/search_intent/live",
                headers=self._get_headers(),
                json=[{
                    "keywords": keywords,
                    "location_code": location_code,
                    "language_code": language_code
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "country": country_code,
                "keywords": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                result["keywords"].append({
                                    "keyword": item.get("keyword"),
                                    "search_intent": item.get("keyword_intent", {}).get("label"),
                                    "intent_probability": item.get("keyword_intent", {}).get("probability"),
                                    "secondary_intents": item.get("secondary_keyword_intents", [])
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_ranked_keywords(
        self,
        domain: str,
        country_code: str = "ES",
        limit: int = 100
    ) -> dict:
        """
        Get all keywords that a domain ranks for.

        Args:
            domain: The domain to analyze
            country_code: Country code (ES, US, GB, etc.)
            limit: Maximum number of keywords (default 100)

        Returns:
            Dict with ranked keywords
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/ranked_keywords/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "location_code": location_code,
                    "language_code": language_code,
                    "limit": limit,
                    "order_by": ["keyword_data.keyword_info.search_volume,desc"]
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain": domain,
                "country": country_code,
                "total_count": 0,
                "keywords": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_count"] = task_result.get("total_count", 0)
                            for item in task_result.get("items", []):
                                kw_data = item.get("keyword_data", {})
                                result["keywords"].append({
                                    "keyword": kw_data.get("keyword"),
                                    "position": item.get("ranked_serp_element", {}).get("serp_item", {}).get("rank_absolute"),
                                    "url": item.get("ranked_serp_element", {}).get("serp_item", {}).get("url"),
                                    "search_volume": kw_data.get("keyword_info", {}).get("search_volume"),
                                    "cpc": kw_data.get("keyword_info", {}).get("cpc"),
                                    "competition": kw_data.get("keyword_info", {}).get("competition")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_serp_competitors(
        self,
        keywords: List[str],
        country_code: str = "ES",
        limit: int = 20
    ) -> dict:
        """
        Find competitors based on SERP overlap for given keywords.

        Args:
            keywords: List of keywords to find competitors for
            country_code: Country code (ES, US, GB, etc.)
            limit: Maximum number of competitors (default 20)

        Returns:
            Dict with competitor domains
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/competitors_domain/live",
                headers=self._get_headers(),
                json=[{
                    "keywords": keywords,
                    "location_code": location_code,
                    "language_code": language_code,
                    "limit": limit
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "keywords": keywords,
                "country": country_code,
                "competitors": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                result["competitors"].append({
                                    "domain": item.get("domain"),
                                    "avg_position": item.get("avg_position"),
                                    "sum_position": item.get("sum_position"),
                                    "intersections": item.get("intersections"),
                                    "full_domain_metrics": item.get("full_domain_metrics", {})
                                })

            return result

    # ==========================================
    # OnPage API - Technical SEO Audits
    # ==========================================

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def analyze_page_seo(self, url: str) -> dict:
        """
        Perform an instant SEO audit of a specific URL.

        Args:
            url: The URL to analyze

        Returns:
            Dict with on-page SEO data
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/on_page/instant_pages",
                headers=self._get_headers(),
                json=[{
                    "url": url,
                    "enable_javascript": True,
                    "enable_browser_rendering": True
                }],
                timeout=120.0  # Longer timeout for rendering
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "url": url,
                "status_code": None,
                "title": None,
                "meta_description": None,
                "h1": [],
                "word_count": 0,
                "images_count": 0,
                "images_without_alt": 0,
                "internal_links": 0,
                "external_links": 0,
                "load_time": None,
                "errors": [],
                "warnings": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                page_info = item.get("page_content", {})
                                meta = item.get("meta", {})

                                result.update({
                                    "status_code": item.get("status_code"),
                                    "title": meta.get("title"),
                                    "meta_description": meta.get("description"),
                                    "h1": meta.get("htags", {}).get("h1", []),
                                    "word_count": page_info.get("plain_text_word_count", 0),
                                    "images_count": item.get("resource_count", {}).get("images", 0),
                                    "images_without_alt": item.get("checks", {}).get("no_image_alt", 0),
                                    "internal_links": item.get("internal_links_count", 0),
                                    "external_links": item.get("external_links_count", 0),
                                    "load_time": item.get("page_timing", {}).get("time_to_interactive")
                                })

                                # Collect errors and warnings
                                checks = item.get("checks", {})
                                for check, value in checks.items():
                                    if value and value > 0:
                                        if "error" in check.lower():
                                            result["errors"].append(f"{check}: {value}")
                                        elif value:
                                            result["warnings"].append(f"{check}: {value}")

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_page_lighthouse(
        self,
        url: str,
        device: str = "mobile"
    ) -> dict:
        """
        Get Lighthouse/Core Web Vitals metrics for a URL.

        Args:
            url: The URL to analyze
            device: Device type ('mobile' or 'desktop')

        Returns:
            Dict with Lighthouse metrics
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/on_page/lighthouse/live/json",
                headers=self._get_headers(),
                json=[{
                    "url": url,
                    "for_mobile": device.lower() == "mobile",
                    "categories": ["performance", "accessibility", "best-practices", "seo"]
                }],
                timeout=120.0  # Lighthouse takes time
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "url": url,
                "device": device,
                "scores": {},
                "core_web_vitals": {},
                "opportunities": [],
                "diagnostics": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            categories = task_result.get("categories", {})

                            # Extract scores
                            for cat_name, cat_data in categories.items():
                                result["scores"][cat_name] = round(cat_data.get("score", 0) * 100)

                            # Extract Core Web Vitals
                            audits = task_result.get("audits", {})
                            cwv_metrics = ["largest-contentful-paint", "first-input-delay",
                                          "cumulative-layout-shift", "first-contentful-paint",
                                          "speed-index", "total-blocking-time", "time-to-interactive"]

                            for metric in cwv_metrics:
                                if metric in audits:
                                    audit = audits[metric]
                                    result["core_web_vitals"][metric] = {
                                        "score": round(audit.get("score", 0) * 100),
                                        "value": audit.get("displayValue"),
                                        "numeric_value": audit.get("numericValue")
                                    }

                            # Extract opportunities
                            for audit_id, audit_data in audits.items():
                                if audit_data.get("details", {}).get("type") == "opportunity":
                                    if audit_data.get("score", 1) < 1:
                                        result["opportunities"].append({
                                            "id": audit_id,
                                            "title": audit_data.get("title"),
                                            "description": audit_data.get("description"),
                                            "savings": audit_data.get("details", {}).get("overallSavingsMs")
                                        })

            return result

    # ==========================================
    # Advanced Backlinks API
    # ==========================================

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_anchor_texts(
        self,
        domain: str,
        limit: int = 100
    ) -> dict:
        """
        Get anchor text distribution for a domain's backlinks.

        Args:
            domain: The domain to analyze
            limit: Maximum number of anchors (default 100)

        Returns:
            Dict with anchor text distribution
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/backlinks/anchors/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "limit": limit,
                    "order_by": ["backlinks,desc"],
                    "include_subdomains": True
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain": domain,
                "total_anchors": 0,
                "anchors": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_anchors"] = task_result.get("total_count", 0)
                            for item in task_result.get("items", []):
                                result["anchors"].append({
                                    "anchor": item.get("anchor"),
                                    "backlinks": item.get("backlinks"),
                                    "referring_domains": item.get("referring_domains"),
                                    "first_seen": item.get("first_seen"),
                                    "last_seen": item.get("last_seen")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_new_lost_backlinks(
        self,
        domain: str,
        date_from: str,
        date_to: str
    ) -> dict:
        """
        Get new and lost backlinks for a domain over a time period.

        Args:
            domain: The domain to analyze
            date_from: Start date (YYYY-MM-DD)
            date_to: End date (YYYY-MM-DD)

        Returns:
            Dict with new/lost backlink trends
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/backlinks/timeseries_new_lost_summary/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "date_from": date_from,
                    "date_to": date_to,
                    "include_subdomains": True
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain": domain,
                "date_from": date_from,
                "date_to": date_to,
                "summary": {
                    "new_backlinks": 0,
                    "lost_backlinks": 0,
                    "new_referring_domains": 0,
                    "lost_referring_domains": 0
                },
                "timeseries": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                result["timeseries"].append({
                                    "date": item.get("date"),
                                    "new_backlinks": item.get("new_backlinks"),
                                    "lost_backlinks": item.get("lost_backlinks"),
                                    "new_referring_domains": item.get("new_referring_domains"),
                                    "lost_referring_domains": item.get("lost_referring_domains")
                                })
                                # Sum up totals
                                result["summary"]["new_backlinks"] += item.get("new_backlinks", 0)
                                result["summary"]["lost_backlinks"] += item.get("lost_backlinks", 0)
                                result["summary"]["new_referring_domains"] += item.get("new_referring_domains", 0)
                                result["summary"]["lost_referring_domains"] += item.get("lost_referring_domains", 0)

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_referring_domains(
        self,
        domain: str,
        limit: int = 100,
        order_by: str = "rank"
    ) -> dict:
        """
        Get detailed list of referring domains.

        Args:
            domain: The domain to analyze
            limit: Maximum number of domains (default 100)
            order_by: Sort by 'rank', 'backlinks', or 'first_seen'

        Returns:
            Dict with referring domains
        """
        order_mapping = {
            "rank": ["rank,desc"],
            "backlinks": ["backlinks,desc"],
            "first_seen": ["first_seen,desc"]
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/backlinks/referring_domains/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "limit": limit,
                    "order_by": order_mapping.get(order_by, ["rank,desc"]),
                    "include_subdomains": True
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain": domain,
                "total_referring_domains": 0,
                "referring_domains": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_referring_domains"] = task_result.get("total_count", 0)
                            for item in task_result.get("items", []):
                                result["referring_domains"].append({
                                    "domain": item.get("domain"),
                                    "rank": item.get("rank"),
                                    "backlinks": item.get("backlinks"),
                                    "dofollow": item.get("dofollow"),
                                    "nofollow": item.get("nofollow"),
                                    "first_seen": item.get("first_seen"),
                                    "last_seen": item.get("last_seen"),
                                    "broken_backlinks": item.get("broken_backlinks", 0)
                                })

            return result

    # ==========================================
    # Content Analysis & Trends API
    # ==========================================

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def analyze_content_sentiment(
        self,
        keyword: str,
        country_code: str = "ES"
    ) -> dict:
        """
        Analyze sentiment and connotations for content related to a keyword.

        Args:
            keyword: The keyword to analyze content for
            country_code: Country code (ES, US, GB, etc.)

        Returns:
            Dict with sentiment analysis
        """
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/content_analysis/sentiment_analysis/live",
                headers=self._get_headers(),
                json=[{
                    "keyword": keyword,
                    "language_code": language_code,
                    "page_type": ["ecommerce", "news", "blog", "reviews"]
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "keyword": keyword,
                "country": country_code,
                "sentiment_distribution": {
                    "positive": 0,
                    "negative": 0,
                    "neutral": 0
                },
                "connotations": [],
                "top_mentions": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            # Sentiment scores
                            sentiment = task_result.get("sentiment_connotations", {})
                            result["sentiment_distribution"] = {
                                "positive": sentiment.get("positive", 0),
                                "negative": sentiment.get("negative", 0),
                                "neutral": sentiment.get("neutral", 0)
                            }

                            # Connotations/themes
                            for item in task_result.get("connotation_types", []):
                                result["connotations"].append({
                                    "type": item.get("connotation_type"),
                                    "count": item.get("count")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_keyword_trends(
        self,
        keywords: List[str],
        country_code: str = "ES",
        date_from: Optional[str] = None
    ) -> dict:
        """
        Get Google Trends data for keywords.

        Args:
            keywords: List of keywords to get trends for
            country_code: Country code (ES, US, GB, etc.)
            date_from: Start date (YYYY-MM-DD), defaults to 12 months ago

        Returns:
            Dict with trend data
        """
        location_code = self._get_location_code(country_code)

        async with httpx.AsyncClient() as client:
            payload = {
                "keywords": keywords,
                "location_code": location_code,
                "type": "web"
            }
            if date_from:
                payload["date_from"] = date_from

            response = await client.post(
                f"{self.BASE_URL}/keywords_data/google_trends/explore/live",
                headers=self._get_headers(),
                json=[payload],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "keywords": keywords,
                "country": country_code,
                "trends": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                if item.get("type") == "google_trends_graph":
                                    for data_point in item.get("data", []):
                                        result["trends"].append({
                                            "date": data_point.get("date_from"),
                                            "values": data_point.get("values", [])
                                        })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_domain_technologies(self, domain: str) -> dict:
        """
        Detect technologies used by a domain.

        Args:
            domain: The domain to analyze

        Returns:
            Dict with detected technologies
        """
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/domain_analytics/technologies/domain_technologies/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain": domain,
                "technologies": [],
                "categories": {}
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                for tech in item.get("technologies", []):
                                    tech_info = {
                                        "name": tech.get("name"),
                                        "category": tech.get("category"),
                                        "version": tech.get("version")
                                    }
                                    result["technologies"].append(tech_info)

                                    # Group by category
                                    cat = tech.get("category", "unknown")
                                    if cat not in result["categories"]:
                                        result["categories"][cat] = []
                                    result["categories"][cat].append(tech.get("name"))

            return result

    # ==========================================
    # DataForSEO Labs - Advanced Analysis (NEW v2.1.0)
    # ==========================================

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_domain_intersection(
        self,
        domain1: str,
        domain2: str,
        country_code: str = "ES",
        limit: int = 100
    ) -> dict:
        """
        Get keywords where both domains rank in the same SERP.
        Essential for competitive analysis - shows shared keyword opportunities.

        Args:
            domain1: First domain to compare
            domain2: Second domain to compare
            country_code: Country code (ES, US, GB, etc.)
            limit: Maximum number of keywords (default 100, max 1000)

        Returns:
            Dict with intersecting keywords and positions for both domains
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/domain_intersection/live",
                headers=self._get_headers(),
                json=[{
                    "target1": domain1,
                    "target2": domain2,
                    "location_code": location_code,
                    "language_code": language_code,
                    "intersections": True,
                    "include_serp_info": True,
                    "limit": limit,
                    "order_by": ["keyword_data.keyword_info.search_volume,desc"]
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain1": domain1,
                "domain2": domain2,
                "country": country_code,
                "total_count": 0,
                "keywords": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_count"] = task_result.get("total_count", 0)
                            for item in task_result.get("items", []):
                                kw_data = item.get("keyword_data", {})
                                kw_info = kw_data.get("keyword_info", {})

                                # Get positions for both domains
                                first_el = item.get("first_domain_serp_element", {})
                                second_el = item.get("second_domain_serp_element", {})

                                result["keywords"].append({
                                    "keyword": kw_data.get("keyword"),
                                    "search_volume": kw_info.get("search_volume"),
                                    "competition": kw_info.get("competition"),
                                    "cpc": kw_info.get("cpc"),
                                    "domain1_position": first_el.get("serp_item", {}).get("rank_absolute"),
                                    "domain1_url": first_el.get("serp_item", {}).get("url"),
                                    "domain2_position": second_el.get("serp_item", {}).get("rank_absolute"),
                                    "domain2_url": second_el.get("serp_item", {}).get("url")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def estimate_traffic(
        self,
        domains: List[str],
        country_code: str = "ES"
    ) -> dict:
        """
        Estimate monthly organic traffic for one or more domains.

        Args:
            domains: List of domains to estimate traffic for (max 1000)
            country_code: Country code (ES, US, GB, etc.)

        Returns:
            Dict with traffic estimates per domain
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/bulk_traffic_estimation/live",
                headers=self._get_headers(),
                json=[{
                    "targets": domains,
                    "location_code": location_code,
                    "language_code": language_code
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "country": country_code,
                "domains": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                metrics = item.get("metrics", {}).get("organic", {})
                                result["domains"].append({
                                    "domain": item.get("target"),
                                    "estimated_traffic": metrics.get("etv", 0),
                                    "keywords_count": metrics.get("count", 0),
                                    "estimated_cost": metrics.get("estimated_paid_traffic_cost", 0),
                                    "avg_position": metrics.get("pos_1", 0) if metrics.get("pos_1") else None
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_keywords_for_site(
        self,
        domain: str,
        country_code: str = "ES",
        limit: int = 100
    ) -> dict:
        """
        Get keywords a site potentially targets based on its content.
        Different from get_ranked_keywords - this analyzes site content for keyword opportunities.

        Args:
            domain: The domain to analyze
            country_code: Country code (ES, US, GB, etc.)
            limit: Maximum number of keywords (default 100)

        Returns:
            Dict with keywords and their metrics
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/keywords_for_site/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "location_code": location_code,
                    "language_code": language_code,
                    "include_serp_info": True,
                    "limit": limit,
                    "order_by": ["keyword_info.search_volume,desc"]
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain": domain,
                "country": country_code,
                "total_count": 0,
                "keywords": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_count"] = task_result.get("total_count", 0)
                            for item in task_result.get("items", []):
                                kw_info = item.get("keyword_info", {})
                                result["keywords"].append({
                                    "keyword": item.get("keyword"),
                                    "search_volume": kw_info.get("search_volume"),
                                    "competition": kw_info.get("competition"),
                                    "cpc": kw_info.get("cpc"),
                                    "keyword_difficulty": item.get("keyword_properties", {}).get("keyword_difficulty")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_historical_rank(
        self,
        domain: str,
        country_code: str = "ES"
    ) -> dict:
        """
        Get historical ranking overview for a domain.
        Shows how the domain's organic presence has changed over time.

        Args:
            domain: The domain to analyze
            country_code: Country code (ES, US, GB, etc.)

        Returns:
            Dict with historical ranking data
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/historical_rank_overview/live",
                headers=self._get_headers(),
                json=[{
                    "target": domain,
                    "location_code": location_code,
                    "language_code": language_code
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "domain": domain,
                "country": country_code,
                "history": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            for item in task_result.get("items", []):
                                metrics = item.get("metrics", {}).get("organic", {})
                                result["history"].append({
                                    "date": item.get("date"),
                                    "keywords_count": metrics.get("count", 0),
                                    "estimated_traffic": metrics.get("etv", 0),
                                    "pos_1": metrics.get("pos_1", 0),
                                    "pos_2_3": metrics.get("pos_2_3", 0),
                                    "pos_4_10": metrics.get("pos_4_10", 0),
                                    "pos_11_20": metrics.get("pos_11_20", 0),
                                    "pos_21_30": metrics.get("pos_21_30", 0)
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_keyword_ideas(
        self,
        keywords: List[str],
        country_code: str = "ES",
        limit: int = 50
    ) -> dict:
        """
        Get keyword ideas based on seed keywords.
        Different from suggestions - this uses DataForSEO's algorithm to find related opportunities.

        Args:
            keywords: List of seed keywords
            country_code: Country code (ES, US, GB, etc.)
            limit: Maximum number of ideas (default 50)

        Returns:
            Dict with keyword ideas
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/keyword_ideas/live",
                headers=self._get_headers(),
                json=[{
                    "keywords": keywords,
                    "location_code": location_code,
                    "language_code": language_code,
                    "include_serp_info": True,
                    "limit": limit,
                    "order_by": ["keyword_info.search_volume,desc"]
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "seed_keywords": keywords,
                "country": country_code,
                "total_count": 0,
                "ideas": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_count"] = task_result.get("total_count", 0)
                            for item in task_result.get("items", []):
                                kw_info = item.get("keyword_info", {})
                                result["ideas"].append({
                                    "keyword": item.get("keyword"),
                                    "search_volume": kw_info.get("search_volume"),
                                    "competition": kw_info.get("competition"),
                                    "cpc": kw_info.get("cpc"),
                                    "keyword_difficulty": item.get("keyword_properties", {}).get("keyword_difficulty"),
                                    "search_intent": item.get("search_intent_info", {}).get("main_intent")
                                })

            return result

    @retry_on_error(max_attempts=3, backoff_factor=1.0)
    async def get_related_keywords(
        self,
        keyword: str,
        country_code: str = "ES",
        limit: int = 50
    ) -> dict:
        """
        Get semantically related keywords.
        Finds keywords that have similar search intent and frequently appear together.

        Args:
            keyword: The keyword to find related keywords for
            country_code: Country code (ES, US, GB, etc.)
            limit: Maximum number of related keywords (default 50)

        Returns:
            Dict with related keywords
        """
        location_code = self._get_location_code(country_code)
        language_code = self._get_language_code(country_code)

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}/dataforseo_labs/google/related_keywords/live",
                headers=self._get_headers(),
                json=[{
                    "keyword": keyword,
                    "location_code": location_code,
                    "language_code": language_code,
                    "include_serp_info": True,
                    "limit": limit,
                    "order_by": ["keyword_data.keyword_info.search_volume,desc"]
                }],
                timeout=60.0
            )
            self._check_response_errors(response)
            data = response.json()

            result = {
                "seed_keyword": keyword,
                "country": country_code,
                "total_count": 0,
                "related_keywords": []
            }

            if data.get("tasks"):
                for task in data["tasks"]:
                    if task.get("result"):
                        for task_result in task["result"]:
                            result["total_count"] = task_result.get("total_count", 0)
                            for item in task_result.get("items", []):
                                kw_data = item.get("keyword_data", {})
                                kw_info = kw_data.get("keyword_info", {})
                                result["related_keywords"].append({
                                    "keyword": kw_data.get("keyword"),
                                    "search_volume": kw_info.get("search_volume"),
                                    "competition": kw_info.get("competition"),
                                    "cpc": kw_info.get("cpc"),
                                    "keyword_difficulty": kw_data.get("keyword_properties", {}).get("keyword_difficulty"),
                                    "se_type": item.get("se_type"),
                                    "depth": item.get("depth")
                                })

            return result

    # ==========================================
    # Helper Methods
    # ==========================================

    def _check_response_errors(self, response: httpx.Response) -> None:
        """Check for API-specific errors in the response."""
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            if response.status_code == 401:
                raise InvalidCredentialsError("Invalid DataForSEO credentials")
            elif response.status_code == 402:
                raise QuotaExceededError("DataForSEO quota exceeded or insufficient balance")
            elif response.status_code == 403:
                raise APINotAvailableError(
                    "This API endpoint is not available in your subscription. "
                    "Visit https://app.dataforseo.com/ to activate it."
                )
            raise

        # Also check for task-level errors
        data = response.json()
        if data.get("tasks"):
            for task in data["tasks"]:
                if task.get("status_code") == 40201:
                    raise QuotaExceededError("DataForSEO task quota exceeded")
                elif task.get("status_code") == 40001:
                    raise InvalidCredentialsError("Invalid DataForSEO credentials in task")
                elif task.get("status_code") == 40301:
                    raise APINotAvailableError(
                        f"API not available: {task.get('status_message', 'Unknown error')}. "
                        "Check your DataForSEO subscription at https://app.dataforseo.com/"
                    )
