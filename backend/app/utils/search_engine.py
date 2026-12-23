"""Public search wrapper using DuckDuckGo Search (ddgs) and Google News RSS."""

from __future__ import annotations

import logging
from typing import Dict, List

from backend.app.utils.rss_monitor import build_google_news_rss_url, fetch_rss_entries

try:
    from ddgs import DDGS
except ImportError:  # pragma: no cover
    try:
        from duckduckgo_search import DDGS  # type: ignore
    except ImportError:
        DDGS = None  # type: ignore

logger = logging.getLogger("signal_stack.search")


def web_search(query: str, max_results: int = 8) -> List[Dict[str, str]]:
    """Run a live DuckDuckGo text search and return normalized hits."""
    if DDGS is None or not query.strip():
        return []
    results: List[Dict[str, str]] = []
    try:
        with DDGS() as ddgs:
            hits = ddgs.text(query, max_results=max_results)
            for item in hits or []:
                url = item.get("href") or item.get("url") or ""
                title = item.get("title") or url
                snippet = item.get("body") or item.get("snippet") or ""
                if url:
                    results.append(
                        {
                            "title": str(title).strip(),
                            "url": str(url).strip(),
                            "snippet": str(snippet).strip(),
                            "published_at": "",
                        }
                    )
    except Exception as exc:
        logger.warning("DuckDuckGo web_search failed for '%s': %s", query, exc)
    return results


def news_search(query: str, max_results: int = 8) -> List[Dict[str, str]]:
    """Run a live DuckDuckGo news search, falling back to Google News RSS if empty."""
    results: List[Dict[str, str]] = []
    if DDGS is not None and query.strip():
        try:
            with DDGS() as ddgs:
                hits = ddgs.news(query, max_results=max_results)
                for item in hits or []:
                    url = item.get("url") or item.get("href") or ""
                    title = item.get("title") or url
                    snippet = item.get("body") or item.get("excerpt") or ""
                    published_at = item.get("date") or ""
                    if url:
                        results.append(
                            {
                                "title": str(title).strip(),
                                "url": str(url).strip(),
                                "snippet": str(snippet).strip(),
                                "published_at": str(published_at).strip(),
                            }
                        )
        except Exception as exc:
            logger.warning("DuckDuckGo news_search failed for '%s': %s", query, exc)

    if not results and query.strip():
        rss_url = build_google_news_rss_url(query)
        rss_res = fetch_rss_entries(rss_url, max_items=max_results)
        for entry in rss_res.get("entries", []):
            results.append(
                {
                    "title": entry["title"],
                    "url": entry["url"],
                    "snippet": entry["text"],
                    "published_at": entry["published_at"].isoformat() if entry.get("published_at") else "",
                }
            )
    return results
