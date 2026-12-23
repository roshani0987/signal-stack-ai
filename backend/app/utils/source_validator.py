"""URL sanitization, SSRF prevention, robots.txt checking, and credibility scoring."""

from __future__ import annotations

import ipaddress
import socket
from functools import lru_cache
from typing import Tuple
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from backend.app.core.config import get_settings

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "127.0.0.1",
    "0.0.0.0",
    "::1",
    "metadata.google.internal",
    "169.254.169.254",
}


def normalize_url(raw_url: str) -> str:
    """Normalize a user-provided URL and ensure scheme is present."""
    cleaned = (raw_url or "").strip()
    if not cleaned:
        return ""
    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"https://{cleaned}"
    return cleaned


def _is_private_or_reserved_ip(ip_str: str) -> bool:
    ip_obj = ipaddress.ip_address(ip_str)
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_url(raw_url: str, resolve_dns: bool = True) -> Tuple[bool, str, str]:
    """
    Validate and sanitize a public HTTP(S) URL while preventing SSRF against
    localhost, metadata endpoints, and private/internal IP ranges.
    Returns (is_valid, normalized_url, error_reason).
    """
    url = normalize_url(raw_url)
    if not url:
        return False, "", "URL cannot be empty."

    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return False, url, f"Unsupported scheme '{parsed.scheme}'. Only HTTP/HTTPS allowed."

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname or "." not in hostname:
        return False, url, "Invalid or incomplete hostname."

    if hostname in BLOCKED_HOSTNAMES or hostname.endswith((".local", ".internal", ".localhost")):
        return False, url, f"Blocked internal or local hostname: {hostname}"

    try:
        if _is_private_or_reserved_ip(hostname):
            return False, url, f"Blocked private/reserved IP address: {hostname}"
    except ValueError:
        pass

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
            for entry in addr_info:
                ip_str = entry[4][0]
                if _is_private_or_reserved_ip(ip_str):
                    return False, url, f"DNS resolved to blocked private/internal IP ({ip_str})."
        except socket.gaierror:
            return True, url, ""

    return True, url, ""


@lru_cache(maxsize=128)
def _fetch_robot_parser(robots_url: str, user_agent: str) -> RobotFileParser | None:
    rp = RobotFileParser()
    try:
        resp = requests.get(
            robots_url,
            headers={"User-Agent": user_agent},
            timeout=5,
        )
        if resp.status_code in {401, 403}:
            rp.parse(["User-agent: *", "Disallow: /"])
            return rp
        if resp.status_code >= 400:
            return None
        rp.parse(resp.text.splitlines())
        return rp
    except Exception:
        return None


def is_robots_allowed(url: str) -> bool:
    """Check robots.txt rules for the target URL."""
    settings = get_settings()
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return False
    # Google News RSS feeds are public syndication endpoints
    if parsed.netloc.lower() == "news.google.com" and parsed.path.startswith("/rss"):
        return True
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = _fetch_robot_parser(robots_url, settings.user_agent)
    if rp is None:
        return True
    return rp.can_fetch(settings.user_agent, url)


def assess_source_credibility(url: str, source_type: str = "webpage", company_domain: str = "") -> float:
    """Estimate source credibility (0-100) transparently using domain and source type heuristics."""
    parsed = urlparse(normalize_url(url))
    host = (parsed.hostname or "").lower()

    if company_domain and company_domain.lower() in host:
        return 92.0
    if any(host.endswith(suffix) for suffix in (".gov", ".gov.in", ".edu", ".ac.in", ".ac.uk", ".org")):
        return 88.0
    if source_type == "internal":
        return 95.0
    if source_type == "google_news_rss" or "news.google.com" in host:
        return 80.0
    if any(
        d in host
        for d in (
            "reuters.com", "bloomberg.com", "techcrunch.com", "forbes.com",
            "economictimes", "livemint", "business-standard", "edsurge.com",
            "icef.com", "timeshighereducation.com", "qs.com", "ugc.gov.in",
            "shiksha.com", "collegedunia.com", "rbi.org.in", "npci.org.in",
        )
    ):
        return 85.0
    if source_type in {"rss", "sitemap"}:
        return 82.0
    if any(d in host for d in ("reddit.com", "quora.com", "trustpilot.com", "g2.com", "capterra.com", "glassdoor", "mouthshut.com")):
        return 68.0
    return 72.0
