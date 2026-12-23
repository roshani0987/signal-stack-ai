"""Automated public website + sitemap + search company research engine."""

from __future__ import annotations

import re
from typing import Any, Dict, List
from urllib.parse import urlparse

from backend.app.services.ai_provider import AIProvider
from backend.app.utils.content_extractor import discover_sitemap_urls
from backend.app.utils.crawler import crawl_url
from backend.app.utils.search_engine import news_search, web_search
from backend.app.utils.source_validator import normalize_url

INDUSTRY_TAXONOMY = [
    ("EdTech & Higher Education", ["university", "college", "study abroad", "admission", "course", "student", "degree", "campus", "scholarship", "test prep", "learning", "edtech", "ielts", "counseling"]),
    ("FinTech & Financial Services", ["payment", "banking", "fintech", "credit", "loan", "upi", "wallet", "investing", "insurance", "wealth", "invoice", "tax", "gateway", "merchant"]),
    ("HealthTech & Healthcare", ["clinic", "doctor", "patient", "health", "hospital", "telemedicine", "diagnostic", "pharmacy", "wellness", "medical", "lab", "consultation"]),
    ("E-Commerce & Retail", ["shop", "store", "cart", "checkout", "delivery", "marketplace", "brand", "retail", "merchandise", "fashion", "electronics"]),
    ("B2B SaaS & Cloud Software", ["saas", "workflow", "automation", "crm", "erp", "cloud", "api", "enterprise", "analytics", "platform", "dashboard"]),
    ("Mobility & Logistics", ["ride", "fleet", "logistics", "delivery", "supply chain", "shipping", "freight", "cab", "transport"]),
]

NON_COMPETITOR_DOMAINS = {
    "wikipedia.org", "linkedin.com", "youtube.com", "facebook.com", "instagram.com",
    "twitter.com", "x.com", "reddit.com", "quora.com", "g2.com", "trustpilot.com",
    "capterra.com", "glassdoor.com", "glassdoor.co.in", "crunchbase.com", "tracxn.com",
    "pitchbook.com", "cbinsights.com", "similarweb.com", "semrush.com", "ahrefs.com",
    "forbes.com", "techcrunch.com", "economictimes.indiatimes.com", "livemint.com",
    "business-standard.com", "yourstory.com", "inc42.com", "medium.com", "substack.com",
    "merriam-webster.com", "dictionary.com", "thesaurus.com", "wiktionary.org",
    "google.com", "news.google.com", "bing.com", "duckduckgo.com", "youtube.com",
    "mouthshut.com", "ambitionbox.com", "indeed.com", "naukri.com", "zoominfo.com",
    "rocketreach.co", "owler.com", "craft.co", "growjo.com", "zippia.com",
    "alternativeto.net", "softwaresuggest.com", "sourceforge.net", "xranks.com",
    "youhavealternatives.com", "compworth.com", "altinc.io", "saasworthy.com",
    "getapp.com", "softwareadvice.com", "slashdot.org", "producthunt.com",
    "toolify.ai", "appsrhino.com", "marketsandmarkets.com",
}

NOISE_BRAND_WORDS = {
    "top", "best", "alternatives", "alternative", "competitors", "competitor", "vs",
    "review", "reviews", "pricing", "companies", "company", "sites", "site", "platforms",
    "platform", "similar", "like", "home", "blog", "news", "india", "global", "online",
    "free", "guide", "compare", "compared", "not", "antonyms", "synonyms", "meaning",
    "definition", "merriam", "webster", "dictionary", "thesaurus", "read", "more",
    "learn", "view", "get", "start", "how", "what", "why", "who", "when", "where",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "jan", "feb", "mar", "apr",
    "jun", "jul", "aug", "sep", "oct", "nov", "dec", "the", "and", "for", "with",
    "from", "about", "contact", "login", "signup", "pricing", "solutions", "features",
    "search", "results", "list", "software", "service", "services", "portal", "app",
    "official", "website", "explore", "discover", "find", "check", "update", "report",
    "today", "week", "month", "year", "new", "here", "this", "that", "their", "your",
}


def _infer_industry(text: str, context_hint: str = "") -> str:
    combined = f"{text} {context_hint}".lower()
    best_industry = "Technology & Digital Services"
    best_hits = 0
    for industry, keywords in INDUSTRY_TAXONOMY:
        hits = sum(1 for kw in keywords if kw in combined)
        if hits > best_hits:
            best_hits = hits
            best_industry = industry
    return best_industry


def _clean_host_to_brand(host: str) -> str:
    base = host.lower().replace("www.", "").split(".")[0]
    base = re.sub(r"[^a-z0-9\-]", "", base)
    if not base or len(base) < 3:
        return ""
    parts = [p.capitalize() for p in base.split("-") if p]
    return " ".join(parts)


def _is_valid_brand_candidate(name: str, company_name: str) -> bool:
    clean = re.sub(r"\s+", " ", (name or "").strip())
    low = clean.lower()
    if len(clean) < 3 or len(clean) > 35:
        return False
    if low == company_name.lower() or company_name.lower() in low:
        return False
    if any(ch.isdigit() for ch in clean) and len(clean) < 5:
        return False
    tokens = [re.sub(r"[^a-z]", "", t.lower()) for t in clean.split()]
    if not tokens or all(t in NOISE_BRAND_WORDS or len(t) < 2 for t in tokens):
        return False
    if any(t in NOISE_BRAND_WORDS for t in tokens):
        return False
    return True


def _extract_competitors_from_search(
    company_name: str,
    company_domain: str,
    hits: List[Dict[str, str]],
    industry: str,
) -> List[Dict[str, str]]:
    """
    Extract genuine competitors dynamically from live search results by prioritizing
    real domain hosts and explicit 'X vs Y' / 'alternatives' brand patterns while
    filtering out dictionary, aggregator, social, and stop-word noise.
    """
    discovered: List[Dict[str, str]] = []
    seen_names: set[str] = {company_name.lower()}
    seen_hosts: set[str] = {company_domain.lower()}

    # Pass 1: Direct competitor domains returned in search results
    for hit in hits:
        url = hit.get("url", "")
        host = (urlparse(url).hostname or "").lower().replace("www.", "")
        if not host or any(b in host for b in NON_COMPETITOR_DOMAINS) or company_domain in host:
            continue
        if host in seen_hosts:
            continue
        brand = _clean_host_to_brand(host)
        if not _is_valid_brand_candidate(brand, company_name):
            continue
        seen_hosts.add(host)
        seen_names.add(brand.lower())
        discovered.append(
            {
                "name": brand,
                "website": f"https://{host}",
                "competitor_type": "Direct",
                "why_it_matters": f"Active competitor platform in {industry} discovered via public search ({hit.get('title', '')[:80]}).",
                "monitoring_focus": "Pricing changes, product launches, partnerships, positioning, expansion, reviews",
            }
        )
        if len(discovered) >= 8:
            return discovered

    # Pass 2: Explicit comparison patterns ("X vs Y", "alternatives like X, Y")
    comp_pattern = re.compile(
        r"(?:vs\.?|versus|alternatives?\s+(?:to|like|include)|competitors?\s+(?:include|like|such\s+as))\s+([A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+)?)",
        flags=re.IGNORECASE,
    )
    for hit in hits:
        url = hit.get("url", "")
        host = (urlparse(url).hostname or "").lower().replace("www.", "")
        if any(d in host for d in ("merriam-webster.com", "dictionary.com", "thesaurus.com", "wiktionary.org")):
            continue
        text_blob = f"{hit.get('title', '')}. {hit.get('snippet', '')}"
        for match in comp_pattern.findall(text_blob):
            cand = match.strip()
            if cand.lower() in seen_names or not _is_valid_brand_candidate(cand, company_name):
                continue
            seen_names.add(cand.lower())
            discovered.append(
                {
                    "name": cand,
                    "website": "",
                    "competitor_type": "Direct",
                    "why_it_matters": f"Explicitly referenced alongside {company_name} in competitive comparisons ({hit.get('title', '')[:75]}).",
                    "monitoring_focus": "Pricing changes, product launches, partnerships, marketing positioning, customer reviews",
                }
            )
            if len(discovered) >= 8:
                return discovered

    return discovered


def _enrich_competitor_websites(competitors: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Resolve missing competitor websites via live search when absent."""
    enriched: List[Dict[str, str]] = []
    for comp in competitors[:10]:
        if not comp.get("website") and comp.get("name"):
            hits = web_search(f'"{comp["name"]}" official website', max_results=3)
            for h in hits:
                host = (urlparse(h["url"]).hostname or "").lower().replace("www.", "")
                if host and not any(b in host for b in NON_COMPETITOR_DOMAINS):
                    comp["website"] = f"https://{host}"
                    break
        enriched.append(comp)
    return enriched


def research_company(company_name: str, website: str, business_context: str = "") -> Dict[str, Any]:
    """
    Research a company dynamically from its public website, sitemap, and DuckDuckGo search.
    Strictly separates Verified Facts, AI-Generated Interpretations, and Unverified Assumptions.
    """
    clean_site = normalize_url(website)
    domain = (urlparse(clean_site).hostname or "").lower().replace("www.", "")
    ai = AIProvider()

    # 1. Crawl homepage + discover sitemap + up to 3 public internal pages
    home_crawl = crawl_url(clean_site, source_type="webpage")
    crawled_pages = []
    if home_crawl["status"] == "SUCCESS" and home_crawl["items"]:
        crawled_pages.append(home_crawl["items"][0])

    sitemap_urls = discover_sitemap_urls(clean_site, limit=6)
    internal_links = home_crawl.get("metadata", {}).get("internal_links", [])[:4]
    candidate_subpages = list(dict.fromkeys(internal_links + sitemap_urls))[:3]

    for link in candidate_subpages:
        sub = crawl_url(link, source_type="webpage")
        if sub["status"] == "SUCCESS" and sub["items"]:
            crawled_pages.append(sub["items"][0])

    # 2. Live DuckDuckGo public search & news search
    overview_hits = web_search(f'"{company_name}" {domain}', max_results=6)
    competitor_hits = (
        web_search(f'"{company_name}" competitors OR alternatives', max_results=8)
        + web_search(f'sites like "{company_name}" {business_context[:40]}', max_results=6)
    )
    news_hits = news_search(f'"{company_name}"', max_results=4)

    combined_site_text = "\n\n".join(f"[{p['url']}] {p['title']}: {p['text'][:2500]}" for p in crawled_pages)
    combined_search_text = "\n".join(f"- {h['title']} ({h['url']}): {h['snippet']}" for h in overview_hits + news_hits)
    combined_all_text = f"{combined_site_text}\n{combined_search_text}\n{business_context}"

    # 3. Verified Facts (strictly anchored in retrieved URLs / crawl status)
    verified_facts: List[str] = []
    if home_crawl["status"] == "SUCCESS" and home_crawl["items"]:
        item = home_crawl["items"][0]
        meta_desc = home_crawl.get("metadata", {}).get("meta_description", "")
        verified_facts.append(f"Public website title retrieved from {item['url']}: \"{item['title']}\".")
        if meta_desc:
            verified_facts.append(f"Public meta description ({item['url']}): \"{meta_desc}\".")
        for page in crawled_pages[1:]:
            verified_facts.append(f"Retrieved public subpage {page['url']} (title: \"{page['title']}\").")
    else:
        verified_facts.append(
            f"Direct crawl of {clean_site} returned status {home_crawl['status']} ({home_crawl.get('error') or 'restricted/unavailable'})."
        )

    if sitemap_urls:
        verified_facts.append(f"Discovered {len(sitemap_urls)} public URLs via {clean_site}/sitemap.xml.")

    for hit in overview_hits[:3]:
        if hit.get("snippet"):
            verified_facts.append(f"Public search record ({hit['url']}): {hit['snippet'][:220]}")

    # 4. Try Gemini JSON synthesis if key is configured
    llm_result = None
    if ai.is_llm_configured:
        sys_prompt = (
            "You are a senior corporate strategy analyst. Analyze ONLY the supplied public website text "
            "and search snippets. Never invent verified facts. Clearly separate facts, interpretations, and assumptions. "
            "Return valid JSON with keys: overview, industry, business_model, positioning, "
            "products_services (list), target_customers (list), ai_interpretations (list), "
            "unverified_assumptions (list), strategic_priorities (list), "
            "competitors (list of 5-8 {name, website, competitor_type, why_it_matters})."
        )
        usr_prompt = (
            f"Company: {company_name}\nWebsite: {clean_site}\nUser Context: {business_context}\n\n"
            f"Crawled Website Content:\n{combined_site_text[:6000]}\n\n"
            f"Public Search Snippets:\n{combined_search_text[:3000]}"
        )
        llm_result = ai.generate_json(sys_prompt, usr_prompt)

    if llm_result and isinstance(llm_result, dict) and llm_result.get("overview"):
        industry = str(llm_result.get("industry") or _infer_industry(combined_all_text, business_context))
        overview = str(llm_result.get("overview"))
        business_model = str(llm_result.get("business_model") or "Requires verification via interview.")
        positioning = str(llm_result.get("positioning") or "Derived from public messaging.")
        products_services = [str(x) for x in (llm_result.get("products_services") or [])][:8]
        target_customers = [str(x) for x in (llm_result.get("target_customers") or [])][:6]
        ai_interpretations = [str(x) for x in (llm_result.get("ai_interpretations") or [])][:6]
        unverified_assumptions = [str(x) for x in (llm_result.get("unverified_assumptions") or [])][:6]
        strategic_priorities = [str(x) for x in (llm_result.get("strategic_priorities") or [])][:5]
        competitors = llm_result.get("competitors") or []
    else:
        industry = _infer_industry(combined_all_text, business_context)
        headings = home_crawl.get("metadata", {}).get("headings", [])
        meta_desc = home_crawl.get("metadata", {}).get("meta_description", "")

        if meta_desc:
            overview = f"{company_name} ({clean_site}) operates in {industry}. Public summary: {meta_desc}"
        elif overview_hits:
            overview = f"{company_name} ({clean_site}) operates in {industry}. Public web summary: {overview_hits[0]['snippet']}"
        else:
            overview = (
                f"{company_name} ({clean_site}) is classified under {industry} based on domain/context signals. "
                "Direct site content was limited or offline; verify details via the adaptive interview."
            )

        products_services = [h[:100] for h in headings[:6] if len(h.split()) >= 2]
        if not products_services:
            products_services = [f"Core {industry} platform & digital offerings (verify exact SKUs in interview)"]

        target_customers = []
        low_text = combined_all_text.lower()
        if any(k in low_text for k in ("student", "applicant", "learner", "abroad")):
            target_customers.append("Students & prospective international applicants")
        if any(k in low_text for k in ("university", "institution", "college", "partner")):
            target_customers.append("Partner universities & higher-education institutions")
        if any(k in low_text for k in ("merchant", "business", "enterprise", "b2b", "team", "company", "clinic")):
            target_customers.append("B2B merchants, clinics, or enterprise teams")
        if any(k in low_text for k in ("consumer", "individual", "user", "customer", "shopper", "patient")):
            target_customers.append("End-consumers / retail users")
        if not target_customers:
            target_customers = [f"Primary buyers in {industry} (verify exact segments in interview)"]

        business_model = (
            f"Inferred {industry} digital platform / marketplace / SaaS model "
            "(exact revenue split between subscriptions, commissions, or transaction fees requires leadership confirmation)."
        )
        positioning = (
            meta_desc[:240]
            if meta_desc
            else f"Positioned as a specialized provider in {industry} serving {', '.join(target_customers[:2])}."
        )

        ai_interpretations = [
            f"Primary industry classification interpreted as '{industry}' from crawled pages and public search snippets.",
            f"Core value proposition appears centered on {', '.join(target_customers[:2])}.",
            "Customer acquisition likely depends on organic search visibility, partner ecosystems, and conversion trust.",
        ]
        unverified_assumptions = [
            "Exact primary revenue streams and highest-margin customer segment (not confirmed on public pages).",
            "Top 3 direct competitors encountered most often in lost deals.",
            "Internal sales objections, churn drivers, and near-term product roadmap.",
            "Specific regulatory or market changes leadership wants tracked weekly.",
        ]
        strategic_priorities = [
            "Customer acquisition & funnel conversion optimization",
            "Competitive differentiation & pricing defense",
            "Monitoring industry, policy, and regulatory shifts",
        ]
        competitors = _extract_competitors_from_search(company_name, domain, competitor_hits, industry)

    # Ensure 5-8 genuine industry competitors from broader search if initial search had < 5
    if len(competitors) < 6:
        broad_hits = web_search(f"top {industry} platforms marketplaces companies India global", max_results=10)
        extra = _extract_competitors_from_search(company_name, domain, broad_hits, industry)
        existing_lower = {c["name"].lower() for c in competitors}
        for comp in extra:
            if comp["name"].lower() not in existing_lower:
                competitors.append(comp)
                existing_lower.add(comp["name"].lower())
            if len(competitors) >= 7:
                break

    competitors = _enrich_competitor_websites(competitors)

    return {
        "overview": overview,
        "industry": industry,
        "business_model": business_model,
        "positioning": positioning,
        "products_services": products_services,
        "target_customers": target_customers,
        "verified_facts": verified_facts,
        "ai_interpretations": ai_interpretations,
        "unverified_assumptions": unverified_assumptions,
        "strategic_priorities": strategic_priorities,
        "competitors": competitors[:10],
        "discovered_rss_links": home_crawl.get("metadata", {}).get("rss_links", []),
        "discovered_internal_links": candidate_subpages + sitemap_urls[:5],
        "research_meta": {
            "provider_mode": ai.active_mode,
            "crawled_pages_count": len(crawled_pages),
            "sitemap_urls_count": len(sitemap_urls),
            "search_hits_count": len(overview_hits) + len(competitor_hits) + len(news_hits),
            "site_crawl_status": home_crawl["status"],
        },
    }
