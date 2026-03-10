"""
tools/scraper_tool.py
URL content scraper tool.
Visits a URL and extracts clean readable text from the page.
Handles errors gracefully (timeouts, blocked pages, bad HTML).
"""

import re
import requests
from bs4 import BeautifulSoup
from typing import Any


# Mimic a real browser to avoid bot-blocking
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

# Tags that hold useful content
CONTENT_TAGS = ["p", "h1", "h2", "h3", "h4", "li", "article", "section", "blockquote"]

# Tags that are noise
NOISE_TAGS = ["script", "style", "nav", "footer", "header", "aside", "form", "iframe"]


def scrape_url(url: str, max_chars: int = 4000) -> dict[str, Any]:
    """
    Scrape and extract clean text content from a URL.

    Args:
        url: The URL to visit and scrape.
        max_chars: Max characters to return (prevents huge pages overloading LLM context).

    Returns:
        dict with keys:
            - success (bool)
            - url (str)
            - title (str)
            - content (str) — cleaned extracted text
            - char_count (int)
            - error (str, only if success=False)
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
        response.raise_for_status()

        # Detect encoding
        response.encoding = response.apparent_encoding or "utf-8"
        html = response.text

        soup = BeautifulSoup(html, "lxml")

        # Remove all noise tags first
        for tag in soup(NOISE_TAGS):
            tag.decompose()

        # Extract page title
        title = ""
        if soup.title and soup.title.string:
            title = soup.title.string.strip()

        # Try to find main content area first
        main_content = (
            soup.find("main")
            or soup.find("article")
            or soup.find(id=re.compile(r"(content|main|article)", re.I))
            or soup.find(class_=re.compile(r"(content|main|article|post)", re.I))
            or soup.body
        )

        if not main_content:
            main_content = soup

        # Extract text from content tags
        text_parts = []
        for tag in main_content.find_all(CONTENT_TAGS):
            text = tag.get_text(separator=" ", strip=True)
            if text and len(text) > 30:  # skip tiny fragments
                text_parts.append(text)

        # Deduplicate while preserving order
        seen = set()
        unique_parts = []
        for part in text_parts:
            key = part[:80]
            if key not in seen:
                seen.add(key)
                unique_parts.append(part)

        full_text = "\n\n".join(unique_parts)

        # Clean up whitespace
        full_text = re.sub(r"\n{3,}", "\n\n", full_text)
        full_text = re.sub(r" {2,}", " ", full_text)

        # Trim to max_chars
        if len(full_text) > max_chars:
            full_text = full_text[:max_chars] + "\n\n[...content truncated...]"

        if not full_text.strip():
            return {
                "success": False,
                "url": url,
                "title": title,
                "content": "",
                "char_count": 0,
                "error": "No readable content found on this page.",
            }

        return {
            "success": True,
            "url": url,
            "title": title,
            "content": full_text.strip(),
            "char_count": len(full_text),
        }

    except requests.exceptions.Timeout:
        return {"success": False, "url": url, "title": "", "content": "", "char_count": 0,
                "error": "Request timed out after 10 seconds."}
    except requests.exceptions.ConnectionError:
        return {"success": False, "url": url, "title": "", "content": "", "char_count": 0,
                "error": "Could not connect to the URL. It may be unreachable."}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "url": url, "title": "", "content": "", "char_count": 0,
                "error": f"HTTP error: {e.response.status_code}"}
    except Exception as e:
        return {"success": False, "url": url, "title": "", "content": "", "char_count": 0,
                "error": f"Unexpected error: {str(e)}"}