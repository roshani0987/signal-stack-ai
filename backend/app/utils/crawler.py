"""Polite, SSRF-safe public web crawler supporting HTML pages and RSS/Google News RSS feeds."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from urllib.parse import urlparse

import dateparser
import requests

from backend.app.core.config import get_settings
from backend.app.utils.content_extractor import extract_webpage_content
from backend.app.utils.deduplication import compute_content_hash
from backend.app.utils.rss_monitor import fetch_rss_entries
from backend.app.utils.source_validator import is_robots_allowed, validate_public_url

logger = logging.getLogger("signal_stack.crawler")

_DOMAIN_LAST_HIT: Dict[str, float] = {}
MIN_DOMAIN_INTERVAL_SECONDS = 0.6


def _respect_rate_limit(url: str) -> None:
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return
    now = time.monotonic()
    prev = _DOMAIN_LAST_HIT.get(host)
    if prev is not None and (now - prev) < MIN_DOMAIN_INTERVAL_SECONDS:
        time.sleep(MIN_DOMAIN_INTERVAL_SECONDS - (now - prev))
    _DOMAIN_LAST_HIT[host] = time.monotonic()


def _parse_date_safe(raw_date: Optional[str]) -> Optional[datetime]:
    if not raw_date:
        return None
    try:
        dt = dateparser.parse(str(raw_date))
        if dt and dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def crawl_url(url: str, source_type: str = "webpage") -> Dict[str, Any]:
    """
    Crawl an approved public URL (HTML or RSS/Google News RSS).
    Handles timeouts, connection errors, HTTP blocks, empty pages, and robots.txt.
    Never fabricates scraped items.
    """
    settings = get_settings()
    ok, clean_url, err = validate_public_url(url)
    if not ok:
        return {
            "status": "BLOCKED",
            "http_status": None,
            "response_time_ms": None,
            "items": [],
            "content_hash": None,
            "error": err,
            "metadata": {},
        }

    if not is_robots_allowed(clean_url):
        return {
            "status": "BLOCKED",
            "http_status": None,
            "response_time_ms": None,
            "items": [],
            "content_hash": None,
            "error": "Crawling disallowed by robots.txt",
            "metadata": {},
        }

    _respect_rate_limit(clean_url)
    started = time.perf_counter()

    if source_type in {"rss", "google_news_rss"} or clean_url.lower().endswith((".xml", ".rss", "/feed", "/rss")) or "news.google.com/rss" in clean_url.lower():
        rss_res = fetch_rss_entries(clean_url)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        items = []
        for entry in rss_res.get("entries", []):
            h = compute_content_hash(entry["title"], entry["text"])
            items.append(
                {
                    "title": entry["title"],
                    "url": entry["url"],
                    "text": entry["text"],
                    "published_at": entry["published_at"],
                    "content_hash": h,
                }
            )
        combined_hash = compute_content_hash(clean_url, "".join(i["content_hash"] for i in items)) if items else None
        return {
            "status": rss_res["status"],
            "http_status": rss_res["http_status"],
            "response_time_ms": elapsed_ms,
            "items": items,
            "content_hash": combined_hash,
            "error": rss_res["error"],
            "metadata": {},
        }

    try:
        resp = requests.get(
            clean_url,
            headers={
                "User-Agent": settings.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=settings.request_timeout,
            allow_redirects=True,
        )
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)

        final_ok, _, final_err = validate_public_url(resp.url)
        if not final_ok:
            return {
                "status": "BLOCKED",
                "http_status": resp.status_code,
                "response_time_ms": elapsed_ms,
                "items": [],
                "content_hash": None,
                "error": f"Redirect blocked: {final_err}",
                "metadata": {},
            }

        if resp.status_code in {401, 403, 429}:
            return {
                "status": "BLOCKED",
                "http_status": resp.status_code,
                "response_time_ms": elapsed_ms,
                "items": [],
                "content_hash": None,
                "error": f"Access restricted or rate-limited (HTTP {resp.status_code})",
                "metadata": {},
            }
        if resp.status_code >= 400:
            return {
                "status": "DEAD",
                "http_status": resp.status_code,
                "response_time_ms": elapsed_ms,
                "items": [],
                "content_hash": None,
                "error": f"HTTP {resp.status_code}",
                "metadata": {},
            }

        extracted = extract_webpage_content(resp.text, resp.url)
        text = extracted["text"]
        if len(text) < 40 and not extracted["meta_description"]:
            return {
                "status": "EMPTY",
                "http_status": resp.status_code,
                "response_time_ms": elapsed_ms,
                "items": [],
                "content_hash": None,
                "error": "No extractable body text found (possibly JS-rendered or minimal content)",
                "metadata": extracted,
            }

        body_text = text if len(text) >= 40 else extracted["meta_description"]
        title = extracted["title"] or resp.url
        content_hash = compute_content_hash(title, body_text)
        return {
            "status": "SUCCESS",
            "http_status": resp.status_code,
            "response_time_ms": elapsed_ms,
            "items": [
                {
                    "title": title,
                    "url": resp.url,
                    "text": body_text[:8000],
                    "published_at": _parse_date_safe(extracted.get("published_at")),
                    "content_hash": content_hash,
                }
            ],
            "content_hash": content_hash,
            "error": None,
            "metadata": extracted,
        }
    except requests.Timeout:
        return {
            "status": "ERROR",
            "http_status": None,
            "response_time_ms": None,
            "items": [],
            "content_hash": None,
            "error": "Request timed out",
            "metadata": {},
        }
    except requests.RequestException as exc:
        return {
            "status": "ERROR",
            "http_status": None,
            "response_time_ms": None,
            "items": [],
            "content_hash": None,
            "error": f"Connection error: {exc}",
            "metadata": {},
        }


def check_source_health_status(url: str, source_type: str = "webpage") -> Dict[str, Any]:
    """Run a non-destructive health probe on a monitored source."""
    res = crawl_url(url, source_type=source_type)
    status_map = {
        "SUCCESS": "HEALTHY",
        "EMPTY": "DEGRADED",
        "ERROR": "DEGRADED",
        "BLOCKED": "BLOCKED",
        "DEAD": "DEAD",
    }
    health = status_map.get(res["status"], "DEGRADED")
    if health == "HEALTHY":
        rec = "Keep active"
    elif health == "BLOCKED":
        rec = "Access restricted (403/429/robots) — replace with RSS or alternative public page"
    elif health == "DEAD":
        rec = "URL returning 4xx/5xx — deactivate or replace source"
    else:
        rec = "Sparse or intermittent response — review or replace source"
    return {
        "health_status": health,
        "http_status": res["http_status"],
        "response_time_ms": res["response_time_ms"],
        "recommendation": rec,
        "error": res["error"],
    }
