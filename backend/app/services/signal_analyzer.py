"""Signal intelligence analyzer separating verified evidence from strategic interpretation."""

from __future__ import annotations

import re
from typing import Any, Dict, Tuple

from backend.app.services.ai_provider import AIProvider

POSITIVE_WORDS = {
    "growth", "improved", "fast", "transparent", "opportunity", "launch", "launched",
    "partnership", "approved", "scholarship", "adoption", "success", "helpful",
    "reliable", "satisfied", "best", "leading", "award", "expansion", "strong",
}
NEGATIVE_WORDS = {
    "complaint", "delay", "delayed", "slow", "issue", "problem", "bug", "error",
    "expensive", "objection", "lost", "churn", "risk", "threat", "penalty", "ban",
    "refund", "fraud", "scam", "hidden", "poor", "confusing", "friction", "outage",
}

THREAT_KEYWORDS = {
    "complaint", "delay", "risk", "threat", "penalty", "restriction", "ban",
    "price drop", "undercut", "lost deal", "churn", "negative", "issue",
    "objection", "refund", "outage", "lawsuit", "competitor launched",
}

OPPORTUNITY_KEYWORDS = {
    "opportunity", "demand", "partnership", "growth", "expansion", "scholarship",
    "new feature", "adoption", "request", "requested", "unmet need", "launch",
    "funding", "intake", "hiring", "award", "collaborate",
}

BUSINESS_AREA_RULES = [
    ("Pricing & Revenue", ["price", "pricing", "fee", "cost", "discount", "revenue", "commission", "plan", "mdr"]),
    ("Product & UX", ["feature", "product", "app", "ux", "bug", "request", "integration", "portal", "dashboard", "automated"]),
    ("Sales & Conversion", ["lead", "conversion", "deal", "objection", "sales", "pipeline", "churn", "onboarding"]),
    ("Regulation & Policy", ["regulation", "policy", "visa", "government", "ugc", "rbi", "compliance", "law", "guideline"]),
    ("Competition & Positioning", ["competitor", "rival", "alternative", "market share", "launch", "partnership"]),
    ("Brand & Customer Trust", ["review", "complaint", "rating", "trust", "support", "feedback", "student", "customer", "patient"]),
]


def analyze_sentiment(text: str) -> Tuple[str, float]:
    """Compute transparent lexicon-based sentiment label and polarity score [-1.0, 1.0]."""
    tokens = re.findall(r"[a-z]+", (text or "").lower())
    if not tokens:
        return "Neutral", 0.0
    pos = sum(1 for t in tokens if t in POSITIVE_WORDS)
    neg = sum(1 for t in tokens if t in NEGATIVE_WORDS)
    raw = (pos - neg) / max(1, pos + neg) if (pos + neg) > 0 else 0.0
    score = round(max(-1.0, min(1.0, raw)), 3)
    if score >= 0.2:
        return "Positive", score
    if score <= -0.2:
        return "Negative", score
    return "Neutral", score


def classify_internal_theme(text: str) -> str:
    """Classify an internal intelligence excerpt into one of the 4 core internal categories."""
    low = (text or "").lower()
    if any(k in low for k in ("product request", "feature request", "requested", "integration", "wish", "needed", "automated", "reminder")):
        return "Product Request"
    if any(k in low for k in ("lost deal", "lost_deal", "lost-deal", "chose competitor", "went with", "switched to")):
        return "Lost-Deal Reason"
    if any(k in low for k in ("objection", "pricing concern", "too expensive", "barrier", "hesitation", "turnaround")):
        return "Sales Objection"
    return "Customer Feedback"


def _pick_evidence_snippet(text: str, max_len: int = 320) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return "No extractable body snippet available."
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rsplit(" ", 1)[0] + "..."


def _classify_business_area(text: str) -> str:
    low = text.lower()
    for area, kws in BUSINESS_AREA_RULES:
        if any(k in low for k in kws):
            return area
    return "Market Strategy"


def analyze_collected_signal(
    company_name: str,
    industry: str,
    category: str,
    title: str,
    content: str,
    source_url: str,
    verification_status: str = "VERIFIED_PUBLIC_SOURCE",
) -> Dict[str, Any]:
    """
    Analyze a crawled webpage, RSS item, or internal document excerpt.
    Explicitly separates verified factual evidence from AI/rule-based strategic interpretation.
    """
    ai = AIProvider()
    evidence_snippet = _pick_evidence_snippet(content or title)
    sentiment_label, sentiment_score = analyze_sentiment(f"{title} {content}")
    is_verified = verification_status in {"VERIFIED_PUBLIC_SOURCE", "INTERNAL_DOCUMENT"}
    internal_theme = classify_internal_theme(content) if category == "INTERNAL" else None

    if ai.is_llm_configured and len((content or "").strip()) >= 40:
        sys_prompt = (
            "You are a corporate intelligence analyst. Based ONLY on the supplied source excerpt, "
            "produce factual analysis without inventing events. Never treat AI confidence as factual proof. "
            "Return JSON with keys: what_happened, why_it_matters, business_area, "
            "signal_polarity (OPPORTUNITY|THREAT|NEUTRAL), urgency_level (HIGH|MEDIUM|LOW), "
            "potential_impact, recommended_action."
        )
        usr_prompt = (
            f"Company: {company_name} ({industry})\nSignal Category: {category}\n"
            f"Title: {title}\nURL: {source_url}\nExcerpt:\n{content[:3500]}"
        )
        llm = ai.generate_json(sys_prompt, usr_prompt)
        if llm and llm.get("what_happened"):
            polarity = str(llm.get("signal_polarity", "NEUTRAL")).upper()
            if polarity not in {"OPPORTUNITY", "THREAT", "NEUTRAL"}:
                polarity = "NEUTRAL"
            urgency_level = str(llm.get("urgency_level", "MEDIUM")).upper()
            if urgency_level not in {"HIGH", "MEDIUM", "LOW"}:
                urgency_level = "MEDIUM"
            return {
                "what_happened": str(llm["what_happened"]),
                "evidence_snippet": evidence_snippet,
                "is_verified": is_verified,
                "verification_status": verification_status,
                "why_it_matters": str(llm.get("why_it_matters") or f"Directly relevant to {company_name}'s {category.lower()} position."),
                "business_area": str(llm.get("business_area") or _classify_business_area(f"{title} {content}")),
                "signal_polarity": polarity,
                "urgency_level": urgency_level,
                "potential_impact": str(llm.get("potential_impact") or "Moderate strategic relevance."),
                "recommended_action": str(llm.get("recommended_action") or "Review signal during weekly briefing."),
                "internal_theme": internal_theme,
                "sentiment_label": sentiment_label,
                "sentiment_score": sentiment_score,
            }

    combined = f"{title} {content}".lower()
    business_area = _classify_business_area(combined)

    threat_hits = sum(1 for k in THREAT_KEYWORDS if k in combined)
    opp_hits = sum(1 for k in OPPORTUNITY_KEYWORDS if k in combined)

    if threat_hits > opp_hits or (sentiment_label == "Negative" and category in {"CUSTOMERS", "INTERNAL"}):
        polarity = "THREAT"
    elif opp_hits > 0 or sentiment_label == "Positive":
        polarity = "OPPORTUNITY"
    else:
        polarity = "NEUTRAL"

    urgency_level = "HIGH" if (polarity == "THREAT" and threat_hits >= 2) or any(w in combined for w in ("urgent", "immediate", "deadline", "policy", "regulation", "lost deal")) else ("MEDIUM" if polarity in {"OPPORTUNITY", "THREAT"} else "LOW")

    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", content or "") if len(s.strip()) > 25]
    factual_lead = sentences[0][:280] if sentences else title
    what_happened = f"[{category}] {title} — Source reports: {factual_lead}"

    if polarity == "THREAT":
        why_matters = (
            f"Highlights friction or competitive/regulatory pressure in {business_area} that could affect "
            f"{company_name}'s conversion or retention."
        )
        impact = f"Downside risk to {business_area.lower()} across {industry} segments if unaddressed."
        action = f"Audit {business_area.lower()} workflows and assign an owner to validate mitigation steps this week."
    elif polarity == "OPPORTUNITY":
        why_matters = (
            f"Surfaces positive momentum, partnership potential, or unmet demand in {business_area} relevant to {company_name}."
        )
        impact = f"Commercial upside in {business_area.lower()} acquisition, retention, or differentiation."
        action = f"Run a targeted campaign or product experiment in {business_area.lower()} backed by this signal."
    else:
        why_matters = f"Establishes baseline {category.lower()} context affecting {business_area} in {industry}."
        impact = f"Informational context for {company_name} monitoring; escalate if follow-on shifts emerge."
        action = "Continue monitoring this source; escalate only if material changes occur."

    return {
        "what_happened": what_happened,
        "evidence_snippet": evidence_snippet,
        "is_verified": is_verified,
        "verification_status": verification_status,
        "why_it_matters": why_matters,
        "business_area": business_area,
        "signal_polarity": polarity,
        "urgency_level": urgency_level,
        "potential_impact": impact,
        "recommended_action": action,
        "internal_theme": internal_theme,
        "sentiment_label": sentiment_label,
        "sentiment_score": sentiment_score,
    }
