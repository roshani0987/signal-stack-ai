"""Dynamic public intelligence source discovery across Customers, Competitors, and Market."""

from __future__ import annotations

from typing import Any, Dict, List
from urllib.parse import urlparse

from backend.app.utils.rss_monitor import build_google_news_rss_url
from backend.app.utils.search_engine import news_search, web_search
from backend.app.utils.source_validator import assess_source_credibility, normalize_url, validate_public_url


def discover_sources_for_company(
    company_name: str,
    website: str,
    industry: str,
    competitors: List[Dict[str, str]],
    discovered_rss_links: List[str] | None = None,
    discovered_internal_links: List[str] | None = None,
    business_context: str = "",
) -> List[Dict[str, Any]]:
    """
    Discover 20+ genuine public sources across CUSTOMERS, COMPETITORS, and MARKET
    using company pages/sitemaps/RSS, Google News RSS feeds, and live DuckDuckGo search.
    Never hardcodes company-specific URLs or fabricates crawl items.
    """
    clean_site = normalize_url(website)
    domain = (urlparse(clean_site).hostname or "").lower().replace("www.", "")
    candidates: List[Dict[str, Any]] = []
    seen_urls: set[str] = set()

    def _add_candidate(
        name: str,
        url: str,
        category: str,
        source_type: str,
        reason: str,
        relevance: float,
        freq: str = "weekly",
    ) -> None:
        ok, norm_url, _ = validate_public_url(url, resolve_dns=False)
        if not ok or norm_url in seen_urls:
            return
        seen_urls.add(norm_url)
        credibility = assess_source_credibility(norm_url, source_type=source_type, company_domain=domain)
        candidates.append(
            {
                "name": name[:250],
                "url": norm_url[:980],
                "category": category,
                "source_type": source_type,
                "reason_for_inclusion": reason,
                "credibility_score": credibility,
                "relevance_score": relevance,
                "update_frequency": freq,
            }
        )

    # 1. Official company website, discovered subpages/sitemap URLs, and official RSS
    _add_candidate(
        name=f"{company_name} Official Homepage",
        url=clean_site,
        category="MARKET",
        source_type="webpage",
        reason=f"Primary public messaging, positioning, and product announcements for {company_name}.",
        relevance=95.0,
        freq="weekly",
    )
    for idx, sub_url in enumerate((discovered_internal_links or [])[:4], start=1):
        path_label = urlparse(sub_url).path.strip("/") or f"Page {idx}"
        _add_candidate(
            name=f"{company_name} Public Page ({path_label[:40]})",
            url=sub_url,
            category="MARKET",
            source_type="sitemap",
            reason=f"Discovered public company subpage/sitemap endpoint tracking {company_name} offerings.",
            relevance=88.0,
            freq="weekly",
        )
    for rss_url in (discovered_rss_links or [])[:3]:
        _add_candidate(
            name=f"{company_name} Official RSS Feed",
            url=rss_url,
            category="MARKET",
            source_type="rss",
            reason=f"Official RSS/Atom feed published by {company_name} for real-time updates.",
            relevance=92.0,
            freq="daily",
        )

    # 2. Google News RSS feeds (reliable real-time syndication across all 3 external categories)
    _add_candidate(
        name=f"Google News RSS: {company_name} Mentions",
        url=build_google_news_rss_url(f'"{company_name}"'),
        category="MARKET",
        source_type="google_news_rss",
        reason=f"Real-time Google News RSS monitoring press, funding, and public mentions of {company_name}.",
        relevance=90.0,
        freq="daily",
    )
    _add_candidate(
        name=f"Google News RSS: {industry} Policy & Regulation",
        url=build_google_news_rss_url(f"{industry} policy regulation government update"),
        category="MARKET",
        source_type="google_news_rss",
        reason=f"Tracks regulatory changes, government policies, and compliance shifts affecting {industry}.",
        relevance=87.0,
        freq="daily",
    )
    _add_candidate(
        name=f"Google News RSS: {industry} Market Trends",
        url=build_google_news_rss_url(f"{industry} market growth trends opportunity"),
        category="MARKET",
        source_type="google_news_rss",
        reason=f"Monitors macro demand, technology shifts, and growth opportunities in {industry}.",
        relevance=85.0,
        freq="weekly",
    )
    _add_candidate(
        name=f"Google News RSS: {company_name} Customer Sentiment & Reviews",
        url=build_google_news_rss_url(f'"{company_name}" OR "{industry}" customer review feedback complaint'),
        category="CUSTOMERS",
        source_type="google_news_rss",
        reason=f"Monitors news and public discussions around customer sentiment and unmet needs in {industry}.",
        relevance=83.0,
        freq="weekly",
    )
    _add_candidate(
        name=f"Google News RSS: {industry} Competitor Launches & Pricing",
        url=build_google_news_rss_url(f"{industry} launch partnership pricing expansion"),
        category="COMPETITORS",
        source_type="google_news_rss",
        reason=f"Tracks competitor product launches, pricing changes, and partnerships in {industry}.",
        relevance=84.0,
        freq="daily",
    )

    # 3. CUSTOMERS — Public reviews, forums, complaints, and Q&A communities via live DuckDuckGo
    customer_queries = [
        f'"{company_name}" reviews OR complaints OR trustpilot OR quora OR reddit',
        f"{industry} customer pain points complaints reviews reddit quora",
    ]
    for q in customer_queries:
        for hit in web_search(q, max_results=6):
            url = hit["url"]
            host = (urlparse(url).hostname or "").lower()
            s_type = "community" if any(k in host for k in ("reddit", "quora", "trustpilot", "g2", "glassdoor", "mouthshut", "shiksha")) else "webpage"
            _add_candidate(
                name=hit["title"] or f"Customer Discussion ({host})",
                url=url,
                category="CUSTOMERS",
                source_type=s_type,
                reason=f"Public customer sentiment, review, or forum thread relevant to {company_name} and {industry} buyers.",
                relevance=85.0 if company_name.lower() in (hit["title"] + hit["snippet"]).lower() else 74.0,
                freq="weekly",
            )

    # 4. COMPETITORS — Competitor sites + competitor Google News RSS + competitor news search
    for comp in competitors[:8]:
        comp_name = comp.get("name", "").strip()
        comp_site = (comp.get("website") or "").strip()
        if comp_site:
            _add_candidate(
                name=f"Competitor Site: {comp_name}",
                url=comp_site,
                category="COMPETITORS",
                source_type="webpage",
                reason=comp.get("why_it_matters") or f"Direct/substitute competitor in {industry} monitored for pricing and positioning.",
                relevance=87.0,
                freq="weekly",
            )
        if comp_name:
            _add_candidate(
                name=f"Competitor News RSS: {comp_name}",
                url=build_google_news_rss_url(f'"{comp_name}"'),
                category="COMPETITORS",
                source_type="google_news_rss",
                reason=f"Real-time news feed tracking launches, partnerships, expansion, and reviews for competitor {comp_name}.",
                relevance=82.0,
                freq="weekly",
            )

    # 5. MARKET — Live DuckDuckGo news & regulatory/industry web search
    ctx_short = " ".join(business_context.split()[:6])
    market_query = f"{industry} {ctx_short} news trends".strip()
    for hit in news_search(market_query, max_results=5) + web_search(f"{industry} regulatory policy report 2025 2026", max_results=5):
        _add_candidate(
            name=hit["title"],
            url=hit["url"],
            category="MARKET",
            source_type="webpage",
            reason=f"Industry, regulatory, or macro market intelligence source for {industry}.",
            relevance=79.0,
            freq="weekly",
        )

    return candidates
