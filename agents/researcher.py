"""
agents/researcher.py
Researcher Agent — the data gatherer.

Takes the Planner's search plan and:
1. Runs all search queries via Tavily.
2. Selects the best URLs to scrape (deduplication + ranking).
3. Scrapes at least 3 URLs for full content.
4. Returns all gathered raw data for the Writer.
"""

import time
from typing import Any
from tools.search_tool import web_search
from tools.scraper_tool import scrape_url
from utils.tracer import AgentTracer


def run_researcher(plan: dict, tracer: AgentTracer, min_scraped: int = 3) -> dict:
    """
    Execute the research plan: search + scrape.

    Args:
        plan: Output from the Planner agent.
        tracer: AgentTracer for logging.
        min_scraped: Minimum URLs to successfully scrape (default 3).

    Returns:
        dict with:
            - search_results (list): all raw search results
            - scraped_pages (list): successfully scraped page contents
            - failed_urls (list): URLs that couldn't be scraped
            - sources (list): deduplicated source list for citations
    """
    search_queries = plan.get("search_queries", [])
    tracer.log("Researcher", "Starting searches", f"{len(search_queries)} queries to run")

    all_search_results = []
    seen_urls: set[str] = set()
    url_candidates: list[dict] = []  # {url, title, snippet, score, query}

    # ── Step 1: Run all searches ─────────────────────────────────────────
    for i, query in enumerate(search_queries, 1):
        tracer.log("Researcher", f"Search {i}/{len(search_queries)}", f'"{query}"')
        result = web_search(query, max_results=5)

        if not result["success"]:
            tracer.log("Researcher", "Search failed", result.get("error", ""), level="warning")
            continue

        all_search_results.append(result)

        for item in result.get("results", []):
            url = item.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                url_candidates.append({
                    "url": url,
                    "title": item.get("title", ""),
                    "snippet": item.get("content", ""),
                    "score": item.get("score", 0.0),
                    "from_query": query,
                })

        time.sleep(0.3)  # gentle rate limiting

    tracer.log(
        "Researcher", "Searches complete",
        f"{len(url_candidates)} unique URLs found",
        level="success"
    )

    # ── Step 2: Rank and select URLs to scrape ────────────────────────────
    # Sort by relevance score descending, take top candidates
    url_candidates.sort(key=lambda x: x["score"], reverse=True)
    # Skip known paywalls / login walls
    skip_domains = {"twitter.com", "x.com", "linkedin.com", "facebook.com",
                    "reddit.com", "instagram.com", "tiktok.com"}
    filtered = [
        c for c in url_candidates
        if not any(d in c["url"] for d in skip_domains)
    ]

    tracer.log("Researcher", "Scraping URLs", f"targeting top {min(len(filtered), 8)} URLs")

    # ── Step 3: Scrape URLs until we have min_scraped successes ──────────
    scraped_pages = []
    failed_urls = []
    attempts = 0

    for candidate in filtered:
        if len(scraped_pages) >= min_scraped + 2:  # get a couple extra for richness
            break

        attempts += 1
        url = candidate["url"]
        tracer.log("Researcher", f"Scraping", url[:70] + ("..." if len(url) > 70 else ""))

        page = scrape_url(url, max_chars=4000)

        if page["success"]:
            page["from_query"] = candidate["from_query"]
            page["relevance_score"] = candidate["score"]
            scraped_pages.append(page)
            tracer.log(
                "Researcher", "Scraped ✓",
                f"{page['char_count']} chars — {page.get('title', '')[:50]}",
                level="success"
            )
        else:
            failed_urls.append({"url": url, "reason": page.get("error", "Unknown")})
            tracer.log("Researcher", "Scrape failed", page.get("error", ""), level="warning")

        time.sleep(0.4)

    if len(scraped_pages) < min_scraped:
        tracer.log(
            "Researcher",
            f"Only {len(scraped_pages)}/{min_scraped} pages scraped successfully",
            "Proceeding with available data",
            level="warning"
        )

    # ── Step 4: Build clean sources list ─────────────────────────────────
    sources = [
        {
            "title": p.get("title", "Untitled"),
            "url": p["url"],
            "chars_extracted": p["char_count"],
        }
        for p in scraped_pages
    ]

    tracer.log(
        "Researcher", "Research complete",
        f"{len(scraped_pages)} pages scraped, {len(failed_urls)} failed",
        level="success"
    )

    return {
        "search_results": all_search_results,
        "scraped_pages": scraped_pages,
        "failed_urls": failed_urls,
        "sources": sources,
    }