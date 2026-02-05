"""
MCP Server for DataForSEO API.

Exposes DataForSEO functionality as MCP tools that can be used
globally across all Claude Code projects.
"""

import asyncio
import json
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import DataForSEOClient, LOCATION_CODES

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


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available DataForSEO tools."""
    return [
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
                        "description": f"Country code. Available: {', '.join(LOCATION_CODES.keys())}",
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
                        "description": f"Country code. Available: {', '.join(LOCATION_CODES.keys())}",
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
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls."""
    try:
        client = get_client()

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
        else:
            return [TextContent(
                type="text",
                text=f"Unknown tool: {name}"
            )]

        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2, ensure_ascii=False)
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
