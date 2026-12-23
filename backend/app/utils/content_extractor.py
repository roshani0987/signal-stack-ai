"""HTML content and sitemap extraction using Trafilatura and BeautifulSoup4."""

from __future__ import annotations

import re
from typing import Any, Dict, List
from urllib.parse import urljoin, urlparse

import requests
import trafilatura
from bs4 import BeautifulSoup

from backend.app.core.config import get_settings
from backend.app.utils.source_validator import is_robots_allowed, validate_public_url


def extract_webpage_content(html: str, url: str) -> Dict[str, Any]:
    """
    Extract clean article title, text, publication date, metadata, and RSS/internal links
    from raw HTML without inventing fields.
    """
    if not html or not html.strip():
        return {
            "title": "",
            "text": "",
            "meta_description": "",
            "published_at": None,
            "headings": [],
            "rss_links": [],
            "internal_links": [],
        }

    soup = BeautifulSoup(html, "html.parser")
    base_host = (urlparse(url).hostname or "").lower().replace("www.", "")

    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    if not title:
        h1 = soup.find("h1")
        if h1:
            title = h1.get_text(" ", strip=True)

    meta_desc = ""
    for attr_name in ("description", "og:description"):
        tag = soup.find("meta", attrs={"name": attr_name}) or soup.find("meta", attrs={"property": attr_name})
        if tag and tag.get("content"):
            meta_desc = str(tag["content"]).strip()
            break

    published_at = None
    for prop in ("article:published_time", "og:published_time", "pubdate", "publish_date", "date"):
        tag = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
        if tag and tag.get("content"):
            published_at = str(tag["content"]).strip()
            break
    if not published_at:
        time_tag = soup.find("time")
        if time_tag:
            published_at = time_tag.get("datetime") or time_tag.get_text(strip=True) or None

    headings: List[str] = []
    for tag in soup.find_all(["h1", "h2", "h3"], limit=20):
        txt = tag.get_text(" ", strip=True)
        if txt and len(txt) > 3:
            headings.append(txt)

    rss_links: List[str] = []
    for link in soup.find_all("link", attrs={"type": re.compile(r"(rss|atom)", re.I)}):
        href = link.get("href")
        if href:
            rss_links.append(urljoin(url, str(href)))

    internal_links: List[str] = []
    for a_tag in soup.find_all("a", href=True):
        href = str(a_tag["href"]).strip()
        label = a_tag.get_text(" ", strip=True).lower()
        full = urljoin(url, href)
        full_host = (urlparse(full).hostname or "").lower().replace("www.", "")
        if full.startswith(("http://", "https://")) and base_host and base_host in full_host:
            if any(
                k in label or k in href.lower()
                for k in (
                    "about", "blog", "news", "product", "service", "pricing",
                    "partner", "university", "course", "study", "scholarship",
                    "faq", "career", "contact", "feature", "solution",
                )
            ):
                clean_full = full.split("#")[0].rstrip("/")
                if clean_full and clean_full != url.rstrip("/") and clean_full not in internal_links:
                    internal_links.append(clean_full)
        if len(internal_links) >= 12:
            break

    extracted_text = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        no_fallback=False,
    ) or ""

    if len(extracted_text.strip()) < 120:
        for unwanted in soup(["script", "style", "noscript", "svg"]):
            unwanted.decompose()
        blocks = [
            el.get_text(" ", strip=True)
            for el in soup.find_all(["p", "li", "h1", "h2", "h3"])
        ]
        cleaned_blocks = [b for b in blocks if len(b) > 20]
        bs_text = "\n".join(cleaned_blocks)
        if len(bs_text) > len(extracted_text):
            extracted_text = bs_text

    return {
        "title": title[:480],
        "text": extracted_text.strip(),
        "meta_description": meta_desc[:600],
        "published_at": published_at,
        "headings": headings,
        "rss_links": rss_links,
        "internal_links": internal_links,
    }


def discover_sitemap_urls(base_url: str, limit: int = 8) -> List[str]:
    """Fetch public sitemap.xml (if present and robots-allowed) and extract key URLs."""
    settings = get_settings()
    parsed = urlparse(base_url)
    if not parsed.scheme or not parsed.netloc:
        return []
    sitemap_url = f"{parsed.scheme}://{parsed.netloc}/sitemap.xml"
    ok, clean_sm, _ = validate_public_url(sitemap_url, resolve_dns=False)
    if not ok or not is_robots_allowed(clean_sm):
        return []
    try:
        resp = requests.get(clean_sm, headers={"User-Agent": settings.user_agent}, timeout=min(6, settings.request_timeout))
        if resp.status_code != 200 or "<loc>" not in resp.text:
            return []
        soup = BeautifulSoup(resp.text, "xml")
        locs = [loc.get_text(strip=True) for loc in soup.find_all("loc") if loc.get_text(strip=True)]
        # Prefer informative public pages over static XML sub-sitemaps if possible
        page_urls = [u for u in locs if not u.lower().endswith(".xml") and u.rstrip("/") != base_url.rstrip("/")]
        return page_urls[:limit]
    except Exception:
        return []
