"""
tools/search_tool.py
Web search tool powered by Tavily API.
Returns structured results with URLs, titles, and content snippets.
"""

import os
from typing import Any
from tavily import TavilyClient


def web_search(query: str, max_results: int = 5) -> dict[str, Any]:
    """
    Perform a web search using Tavily API.

    Args:
        query: The search query string.
        max_results: Number of results to return (default 5).

    Returns:
        dict with keys:
            - success (bool)
            - query (str)
            - results (list of dicts with title, url, content, score)
            - error (str, only if success=False)
    """
    try:
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            return {
                "success": False,
                "query": query,
                "results": [],
                "error": "TAVILY_API_KEY not set in environment.",
            }

        client = TavilyClient(api_key=api_key)
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_answer=True,
            include_raw_content=False,
        )

        results = []
        for item in response.get("results", []):
            results.append(
                {
                    "title": item.get("title", "No title"),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                    "score": round(item.get("score", 0.0), 3),
                }
            )

        return {
            "success": True,
            "query": query,
            "quick_answer": response.get("answer", ""),
            "results": results,
        }

    except Exception as e:
        return {
            "success": False,
            "query": query,
            "results": [],
            "error": f"Search failed: {str(e)}",
        }