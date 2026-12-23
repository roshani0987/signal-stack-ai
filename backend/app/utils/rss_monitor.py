"""RSS, Atom, and Google News RSS feed monitoring using feedparser."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus

import feedparser
import requests

from backend.app.core.config import get_settings
from backend.app.utils.source_validator import is_robots_allowed, validate_public_url


def build_google_news_rss_url(query: str, gl: str = "IN", hl: str = "en-IN") -> str:
    """Build a public Google News RSS search feed URL."""
    q = quote_plus(query.strip())
    return f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={gl}:en"


def _parse_feed_date(entry: Any) -> Optional[datetime]:
    for field in ("published", "updated", "created"):
        raw = entry.get(field)
        if raw:
            try:
                dt = parsedate_to_datetime(str(raw))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except Exception:
                pass
    struct = entry.get("published_parsed") or entry.get("updated_parsed")
    if struct:
        try:
            return datetime(*struct[:6], tzinfo=timezone.utc)
        except Exception:
            return None
    return None


def strip_html(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", " ", text or "")
    cleaned = re.sub(r"\s+", " ", unescape(cleaned)).strip()
    return cleaned


def fetch_rss_entries(feed_url: str, max_items: int = 8) -> Dict[str, Any]:
    """Fetch and parse a public RSS/Atom or Google News RSS feed safely."""
    settings = get_settings()
    ok, clean_url, err = validate_public_url(feed_url)
    if not ok:
        return {"status": "BLOCKED", "http_status": None, "entries": [], "error": err}

    if not is_robots_allowed(clean_url):
        return {"status": "BLOCKED", "http_status": None, "entries": [], "error": "Disallowed by robots.txt"}

    try:
        resp = requests.get(
            clean_url,
            headers={"User-Agent": settings.user_agent},
            timeout=settings.request_timeout,
        )
        if resp.status_code in {401, 403, 429}:
            return {"status": "BLOCKED", "http_status": resp.status_code, "entries": [], "error": f"HTTP {resp.status_code}"}
        if resp.status_code >= 400:
            return {"status": "DEAD", "http_status": resp.status_code, "entries": [], "error": f"HTTP {resp.status_code}"}

        parsed = feedparser.parse(resp.content)
        entries: List[Dict[str, Any]] = []
        for entry in (parsed.entries or [])[:max_items]:
            link = str(entry.get("link") or clean_url).strip()
            title = str(entry.get("title") or "Untitled Feed Item").strip()
            summary = str(entry.get("summary") or entry.get("description") or "").strip()
            summary_clean = strip_html(summary)
            entries.append(
                {
                    "title": title[:480],
                    "url": link,
                    "published_at": _parse_feed_date(entry),
                    "text": summary_clean or title,
                }
            )
        return {"status": "SUCCESS", "http_status": resp.status_code, "entries": entries, "error": None}
    except requests.Timeout:
        return {"status": "ERROR", "http_status": None, "entries": [], "error": "Request timed out"}
    except Exception as exc:
        return {"status": "ERROR", "http_status": None, "entries": [], "error": str(exc)}
