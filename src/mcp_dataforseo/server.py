"""
MCP Server for DataForSEO API.

Exposes DataForSEO functionality as MCP tools that can be used
globally across all Claude Code projects.

Version: 2.1.0
- 24 total tools (6 new from official server patterns)
- DataForSEO Labs API support (expanded)
- OnPage & Lighthouse API support
- Advanced Backlinks API support
- Content Analysis & Trends API support

New in 2.1.0:
- get_domain_intersection: Keywords shared between two domains
- estimate_traffic: Bulk traffic estimation for domains
- get_keywords_for_site: Keywords a site targets
- get_historical_rank: Historical ranking overview
- get_keyword_ideas: Keyword ideas from seeds
- get_related_keywords: Semantically related keywords
"""

import asyncio
import json
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import (
    DataForSEOClient,
    LOCATION_CODES,
    DataForSEOError,
    QuotaExceededError,
    InvalidCredentialsError,
    APINotAvailableError
)

# Initialize the MCP server
server = Server("dataforseo")

# Lazy-initialized client (initialized on first use)
_client: DataForSEOClient | None = None


def get_client() -> DataForSEOClient:
    """Get or create the DataForSEO client."""
    global _client
    if _client is None:
        _client = DataForSEOClient()
    return _client


# Country codes description for tool schemas
COUNTRY_CODES_DESC = f"Country code. Available: {', '.join(LOCATION_CODES.keys())}"


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available DataForSEO tools."""
    return [
        # ==========================================
        # Original Tools (5)
        # ==========================================
        Tool(
            name="check_serp_position",
            description=(
                "Check the current Google ranking position for a domain on a specific keyword. "
                "Returns position, URL, title, and SERP features."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "The search keyword to check"
                    },
                    "domain": {
                        "type": "string",
                        "description": "The domain to find in search results (e.g., 'espacioneon.com')"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "depth": {
                        "type": "integer",
                        "description": "Number of results to check (default 100)",
                        "default": 100
                    }
                },
                "required": ["keyword", "domain"]
            }
        ),
        Tool(
            name="get_backlinks_summary",
            description=(
                "Get backlink profile summary for a domain. "
                "Returns total backlinks, referring domains, domain rank, and more."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze (e.g., 'espacioneon.com')"
                    }
                },
                "required": ["domain"]
            }
        ),
        Tool(
            name="find_competitors",
            description=(
                "Find SEO competitors for a domain based on shared backlinks. "
                "Returns competitor domains with relevance scores."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to find competitors for"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of competitors to return (default 10)",
                        "default": 10
                    }
                },
                "required": ["domain"]
            }
        ),
        Tool(
            name="research_keywords",
            description=(
                "Get search volume and competition metrics for keywords. "
                "Returns volume, CPC, competition level, and monthly trends."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of keywords to research"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    }
                },
                "required": ["keywords"]
            }
        ),
        Tool(
            name="get_domain_rank",
            description=(
                "Get the Domain Rank (authority metric) for a domain. "
                "Returns rank score, backlink count, and referring domains."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to check"
                    }
                },
                "required": ["domain"]
            }
        ),

        # ==========================================
        # DataForSEO Labs - Keyword Research (5)
        # ==========================================
        Tool(
            name="get_keyword_difficulty",
            description=(
                "Get keyword difficulty scores (0-100) for keywords. "
                "Higher scores mean harder to rank. Also returns search volume and competition level."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of keywords to analyze (max 1000)"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    }
                },
                "required": ["keywords"]
            }
        ),
        Tool(
            name="get_keyword_suggestions",
            description=(
                "Get keyword suggestions based on a seed keyword. "
                "Returns related keywords with volume, difficulty, and CPC."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "seed_keyword": {
                        "type": "string",
                        "description": "The seed keyword to generate suggestions from"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of suggestions (default 50)",
                        "default": 50
                    }
                },
                "required": ["seed_keyword"]
            }
        ),
        Tool(
            name="get_search_intent",
            description=(
                "Classify search intent of keywords: informational, commercial, transactional, or navigational. "
                "Returns intent type with probability score."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of keywords to classify"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    }
                },
                "required": ["keywords"]
            }
        ),
        Tool(
            name="get_ranked_keywords",
            description=(
                "Get all keywords that a domain ranks for in Google. "
                "Returns keywords with positions, URLs, and search volumes."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze (e.g., 'espacioneon.com')"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of keywords (default 100)",
                        "default": 100
                    }
                },
                "required": ["domain"]
            }
        ),
        Tool(
            name="get_serp_competitors",
            description=(
                "Find competitors based on SERP overlap. "
                "Given a list of keywords, returns domains that rank for the same keywords."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of keywords to find competitors for"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of competitors (default 20)",
                        "default": 20
                    }
                },
                "required": ["keywords"]
            }
        ),

        # ==========================================
        # OnPage & Lighthouse API (2)
        # ==========================================
        Tool(
            name="analyze_page_seo",
            description=(
                "Perform an instant on-page SEO audit of a URL. "
                "Returns title, meta, headings, word count, images, links, and technical issues."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full URL to analyze (e.g., 'https://example.com/page')"
                    }
                },
                "required": ["url"]
            }
        ),
        Tool(
            name="get_page_lighthouse",
            description=(
                "Get Lighthouse/Core Web Vitals metrics for a URL. "
                "Returns performance, accessibility, SEO scores, LCP, FID, CLS, and optimization opportunities."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The full URL to analyze"
                    },
                    "device": {
                        "type": "string",
                        "enum": ["mobile", "desktop"],
                        "description": "Device type for the audit (default: mobile)",
                        "default": "mobile"
                    }
                },
                "required": ["url"]
            }
        ),

        # ==========================================
        # Advanced Backlinks API (3)
        # ==========================================
        Tool(
            name="get_anchor_texts",
            description=(
                "Get anchor text distribution for a domain's backlinks. "
                "Useful for link profile analysis and identifying over-optimization."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of anchors (default 100)",
                        "default": 100
                    }
                },
                "required": ["domain"]
            }
        ),
        Tool(
            name="get_new_lost_backlinks",
            description=(
                "Monitor backlinks gained and lost over a time period. "
                "Useful for tracking link building efforts and detecting negative SEO."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze"
                    },
                    "date_from": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD)"
                    },
                    "date_to": {
                        "type": "string",
                        "description": "End date (YYYY-MM-DD)"
                    }
                },
                "required": ["domain", "date_from", "date_to"]
            }
        ),
        Tool(
            name="get_referring_domains",
            description=(
                "Get detailed list of domains linking to a target. "
                "Returns domain authority, backlink counts, dofollow ratio, and dates."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of referring domains (default 100)",
                        "default": 100
                    },
                    "order_by": {
                        "type": "string",
                        "enum": ["rank", "backlinks", "first_seen"],
                        "description": "Sort order (default: rank)",
                        "default": "rank"
                    }
                },
                "required": ["domain"]
            }
        ),

        # ==========================================
        # Content Analysis & Trends API (3)
        # ==========================================
        Tool(
            name="analyze_content_sentiment",
            description=(
                "Analyze sentiment of content related to a keyword. "
                "Returns positive/negative/neutral distribution and connotations."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "The keyword to analyze content for"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    }
                },
                "required": ["keyword"]
            }
        ),
        Tool(
            name="get_keyword_trends",
            description=(
                "Get Google Trends data for keywords. "
                "Shows search interest over time for seasonality and trend analysis."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of keywords to get trends for (max 5)"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "date_from": {
                        "type": "string",
                        "description": "Start date (YYYY-MM-DD), defaults to 12 months ago"
                    }
                },
                "required": ["keywords"]
            }
        ),
        Tool(
            name="get_domain_technologies",
            description=(
                "Detect technologies used by a domain. "
                "Returns CMS, analytics, CDN, frameworks, and other detected technologies."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze"
                    }
                },
                "required": ["domain"]
            }
        ),

        # ==========================================
        # DataForSEO Labs - Advanced Analysis (6) - NEW v2.1.0
        # ==========================================
        Tool(
            name="get_domain_intersection",
            description=(
                "Get keywords where both domains rank in the same SERP. "
                "Essential for competitive analysis - shows shared keyword opportunities with positions for both domains."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain1": {
                        "type": "string",
                        "description": "First domain to compare (e.g., 'espacioneon.com')"
                    },
                    "domain2": {
                        "type": "string",
                        "description": "Second domain to compare (e.g., 'competitor.com')"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of keywords (default 100, max 1000)",
                        "default": 100
                    }
                },
                "required": ["domain1", "domain2"]
            }
        ),
        Tool(
            name="estimate_traffic",
            description=(
                "Estimate monthly organic traffic for one or more domains. "
                "Returns estimated visitors, keyword counts, and traffic value."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domains": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of domains to estimate traffic for (max 1000)"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    }
                },
                "required": ["domains"]
            }
        ),
        Tool(
            name="get_keywords_for_site",
            description=(
                "Get keywords a site potentially targets based on its content. "
                "Different from get_ranked_keywords - analyzes site content for keyword opportunities."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of keywords (default 100)",
                        "default": 100
                    }
                },
                "required": ["domain"]
            }
        ),
        Tool(
            name="get_historical_rank",
            description=(
                "Get historical ranking overview for a domain. "
                "Shows how organic presence changed over time: traffic, keyword counts, position distribution."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "The domain to analyze"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    }
                },
                "required": ["domain"]
            }
        ),
        Tool(
            name="get_keyword_ideas",
            description=(
                "Get keyword ideas based on seed keywords. "
                "Uses DataForSEO's algorithm to find related opportunities with volume, difficulty, and intent."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of seed keywords"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of ideas (default 50)",
                        "default": 50
                    }
                },
                "required": ["keywords"]
            }
        ),
        Tool(
            name="get_related_keywords",
            description=(
                "Get semantically related keywords. "
                "Finds keywords with similar search intent that frequently appear together in SERPs."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "The keyword to find related keywords for"
                    },
                    "country_code": {
                        "type": "string",
                        "description": COUNTRY_CODES_DESC,
                        "default": "ES"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of related keywords (default 50)",
                        "default": 50
                    }
                },
                "required": ["keyword"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls."""
    try:
        client = get_client()

        # Original tools
        if name == "check_serp_position":
            result = await client.check_serp_position(
                keyword=arguments["keyword"],
                domain=arguments["domain"],
                country_code=arguments.get("country_code", "ES"),
                depth=arguments.get("depth", 100)
            )
        elif name == "get_backlinks_summary":
            result = await client.get_backlinks_summary(
                domain=arguments["domain"]
            )
        elif name == "find_competitors":
            result = await client.find_competitors(
                domain=arguments["domain"],
                limit=arguments.get("limit", 10)
            )
        elif name == "research_keywords":
            result = await client.research_keywords(
                keywords=arguments["keywords"],
                country_code=arguments.get("country_code", "ES")
            )
        elif name == "get_domain_rank":
            result = await client.get_domain_rank(
                domain=arguments["domain"]
            )

        # DataForSEO Labs - Keyword Research
        elif name == "get_keyword_difficulty":
            result = await client.get_keyword_difficulty(
                keywords=arguments["keywords"],
                country_code=arguments.get("country_code", "ES")
            )
        elif name == "get_keyword_suggestions":
            result = await client.get_keyword_suggestions(
                seed_keyword=arguments["seed_keyword"],
                country_code=arguments.get("country_code", "ES"),
                limit=arguments.get("limit", 50)
            )
        elif name == "get_search_intent":
            result = await client.get_search_intent(
                keywords=arguments["keywords"],
                country_code=arguments.get("country_code", "ES")
            )
        elif name == "get_ranked_keywords":
            result = await client.get_ranked_keywords(
                domain=arguments["domain"],
                country_code=arguments.get("country_code", "ES"),
                limit=arguments.get("limit", 100)
            )
        elif name == "get_serp_competitors":
            result = await client.get_serp_competitors(
                keywords=arguments["keywords"],
                country_code=arguments.get("country_code", "ES"),
                limit=arguments.get("limit", 20)
            )

        # OnPage & Lighthouse
        elif name == "analyze_page_seo":
            result = await client.analyze_page_seo(
                url=arguments["url"]
            )
        elif name == "get_page_lighthouse":
            result = await client.get_page_lighthouse(
                url=arguments["url"],
                device=arguments.get("device", "mobile")
            )

        # Advanced Backlinks
        elif name == "get_anchor_texts":
            result = await client.get_anchor_texts(
                domain=arguments["domain"],
                limit=arguments.get("limit", 100)
            )
        elif name == "get_new_lost_backlinks":
            result = await client.get_new_lost_backlinks(
                domain=arguments["domain"],
                date_from=arguments["date_from"],
                date_to=arguments["date_to"]
            )
        elif name == "get_referring_domains":
            result = await client.get_referring_domains(
                domain=arguments["domain"],
                limit=arguments.get("limit", 100),
                order_by=arguments.get("order_by", "rank")
            )

        # Content Analysis & Trends
        elif name == "analyze_content_sentiment":
            result = await client.analyze_content_sentiment(
                keyword=arguments["keyword"],
                country_code=arguments.get("country_code", "ES")
            )
        elif name == "get_keyword_trends":
            result = await client.get_keyword_trends(
                keywords=arguments["keywords"],
                country_code=arguments.get("country_code", "ES"),
                date_from=arguments.get("date_from")
            )
        elif name == "get_domain_technologies":
            result = await client.get_domain_technologies(
                domain=arguments["domain"]
            )

        # DataForSEO Labs - Advanced Analysis (NEW v2.1.0)
        elif name == "get_domain_intersection":
            result = await client.get_domain_intersection(
                domain1=arguments["domain1"],
                domain2=arguments["domain2"],
                country_code=arguments.get("country_code", "ES"),
                limit=arguments.get("limit", 100)
            )
        elif name == "estimate_traffic":
            result = await client.estimate_traffic(
                domains=arguments["domains"],
                country_code=arguments.get("country_code", "ES")
            )
        elif name == "get_keywords_for_site":
            result = await client.get_keywords_for_site(
                domain=arguments["domain"],
                country_code=arguments.get("country_code", "ES"),
                limit=arguments.get("limit", 100)
            )
        elif name == "get_historical_rank":
            result = await client.get_historical_rank(
                domain=arguments["domain"],
                country_code=arguments.get("country_code", "ES")
            )
        elif name == "get_keyword_ideas":
            result = await client.get_keyword_ideas(
                keywords=arguments["keywords"],
                country_code=arguments.get("country_code", "ES"),
                limit=arguments.get("limit", 50)
            )
        elif name == "get_related_keywords":
            result = await client.get_related_keywords(
                keyword=arguments["keyword"],
                country_code=arguments.get("country_code", "ES"),
                limit=arguments.get("limit", 50)
            )

        else:
            return [TextContent(
                type="text",
                text=f"Unknown tool: {name}"
            )]

        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2, ensure_ascii=False)
        )]

    except QuotaExceededError as e:
        return [TextContent(
            type="text",
            text=f"⚠️ Quota Exceeded: {str(e)}\n\nCheck your DataForSEO balance at https://app.dataforseo.com/"
        )]
    except InvalidCredentialsError as e:
        return [TextContent(
            type="text",
            text=f"🔐 Authentication Error: {str(e)}\n\nVerify DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD environment variables."
        )]
    except APINotAvailableError as e:
        return [TextContent(
            type="text",
            text=f"📦 API Not Available: {str(e)}\n\nTo activate this API:\n1. Go to https://app.dataforseo.com/\n2. Navigate to Billing → API Products\n3. Activate the required API (pay-as-you-go)"
        )]
    except DataForSEOError as e:
        return [TextContent(
            type="text",
            text=f"DataForSEO Error: {str(e)}"
        )]
    except Exception as e:
        return [TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


def main():
    """Main entry point for the MCP server."""
    async def run():
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options()
            )

    asyncio.run(run())


if __name__ == "__main__":
    main()
