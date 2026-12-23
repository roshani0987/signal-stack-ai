"""Explainable 7-dimension signal ranking engine with separate reliability and evidence metrics."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from backend.app.core.config import get_runtime_weights

URGENCY_KEYWORDS = {
    "immediate", "today", "urgent", "deadline", "policy", "regulation",
    "ban", "pricing", "launched", "new", "acquisition", "breach", "outage",
    "fee", "visa", "admission", "intake", "alert", "rbi", "ugc",
}

IMPACT_KEYWORDS = {
    "revenue", "pricing", "market", "competitor", "customer", "churn",
    "expansion", "partnership", "conversion", "product", "regulatory",
    "funding", "enterprise", "lost", "objection", "refund", "growth",
}


def _clamp(val: float, low: float = 0.0, high: float = 100.0) -> float:
    return round(max(low, min(high, val)), 2)


def compute_recency_score(published_at: Optional[datetime], discovered_at: Optional[datetime]) -> float:
    ref = published_at or discovered_at
    if ref is None:
        return 60.0
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    age_days = max(0.0, (datetime.now(timezone.utc) - ref).total_seconds() / 86400.0)
    if age_days <= 2:
        return 96.0
    if age_days <= 7:
        return 88.0
    if age_days <= 14:
        return 76.0
    if age_days <= 30:
        return 62.0
    if age_days <= 90:
        return 42.0
    return 25.0


def score_intelligence_signal(
    title: str,
    content: str,
    company_name: str,
    company_keywords: list[str],
    category: str,
    source_credibility: float,
    published_at: Optional[datetime],
    discovered_at: Optional[datetime],
    is_changed: bool = False,
    evidence_snippet: str = "",
    signal_polarity: str = "NEUTRAL",
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Score a signal across 7 distinct dimensions (0-100):
    source_reliability, evidence_strength, strategic_relevance,
    business_impact, urgency_score, recency_score, novelty_score.
    """
    w = get_runtime_weights()
    if weights:
        w.update(weights)
    weight_sum = sum(w.values()) or 1.0
    norm_w = {k: v / weight_sum for k, v in w.items()}

    combined_text = f"{title} {content}".lower()

    # 1. Source Reliability (strictly derived from source credibility, independent of AI text)
    source_reliability = _clamp(source_credibility)

    # 2. Evidence Strength (anchored in verbatim text length, publication timestamp, and source reliability)
    snippet_len = len((evidence_snippet or "").strip())
    evidence_strength = _clamp(
        35.0
        + (30.0 if snippet_len >= 80 else (15.0 if snippet_len >= 25 else 0.0))
        + (20.0 if published_at else 5.0)
        + (15.0 if source_reliability >= 75 else 5.0)
    )

    # 3. Strategic Relevance
    rel_score = 46.0
    if company_name.lower() in combined_text:
        rel_score += 30.0
    kw_hits = sum(1 for kw in company_keywords if kw and kw.lower() in combined_text)
    rel_score += min(24.0, kw_hits * 6.0)
    if category == "INTERNAL":
        rel_score = max(rel_score, 88.0)
    strategic_relevance = _clamp(rel_score)

    # 4. Business Impact
    imp_hits = sum(1 for kw in IMPACT_KEYWORDS if kw in combined_text)
    imp_score = 44.0 + min(40.0, imp_hits * 8.0)
    if signal_polarity in {"OPPORTUNITY", "THREAT"}:
        imp_score += 10.0
    business_impact = _clamp(imp_score)

    # 5. Urgency
    urg_hits = sum(1 for kw in URGENCY_KEYWORDS if kw in combined_text)
    urg_score = 38.0 + min(42.0, urg_hits * 9.0)
    if signal_polarity == "THREAT":
        urg_score += 12.0
    urgency_score = _clamp(urg_score)

    # 6. Recency
    recency_score = _clamp(compute_recency_score(published_at, discovered_at))

    # 7. Novelty
    novelty_score = 88.0 if is_changed else (78.0 if published_at else 68.0)

    total_score = _clamp(
        source_reliability * norm_w.get("source_reliability", 0.14)
        + evidence_strength * norm_w.get("evidence_strength", 0.12)
        + strategic_relevance * norm_w.get("strategic_relevance", 0.22)
        + business_impact * norm_w.get("business_impact", 0.20)
        + urgency_score * norm_w.get("urgency_score", 0.14)
        + recency_score * norm_w.get("recency_score", 0.10)
        + novelty_score * norm_w.get("novelty_score", 0.08)
    )

    if total_score >= 73.0:
        priority_tier = "HIGH"
    elif total_score >= 54.0:
        priority_tier = "MEDIUM"
    else:
        priority_tier = "LOW"

    reasons = []
    if strategic_relevance >= 75:
        reasons.append(f"strong strategic match ({strategic_relevance:.0f})")
    if business_impact >= 70:
        reasons.append(f"high commercial impact ({business_impact:.0f})")
    if urgency_score >= 70:
        reasons.append(f"time-sensitive signals ({urgency_score:.0f})")
    if source_reliability >= 80:
        reasons.append(f"reliable source ({source_reliability:.0f})")
    if evidence_strength >= 75:
        reasons.append(f"solid evidence ({evidence_strength:.0f})")
    if recency_score >= 80:
        reasons.append(f"recent discovery ({recency_score:.0f})")

    explanation = (
        f"Score {total_score:.1f}/100 ({priority_tier}) driven by "
        + (", ".join(reasons) if reasons else "balanced baseline criteria")
        + "."
    )

    return {
        "source_reliability": source_reliability,
        "evidence_strength": evidence_strength,
        "strategic_relevance": strategic_relevance,
        "business_impact": business_impact,
        "urgency_score": urgency_score,
        "recency_score": recency_score,
        "novelty_score": novelty_score,
        "total_score": total_score,
        "priority_tier": priority_tier,
        "score_explanation": explanation,
    }
