"""FastAPI REST API routes for Signal Stack AI."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.core.config import (
    get_runtime_weights,
    get_settings,
    set_runtime_gemini_config,
    update_runtime_weights,
)
from backend.app.core.database import get_db
from backend.app.models.entities import (
    AuditLog,
    Company,
    Competitor,
    CrawlHistory,
    IntelligenceBrief,
    IntelligenceSignal,
    IntelligenceSource,
    InternalDocument,
    InterviewQuestion,
    RecommendedAction,
    SourceHealthReport,
)
from backend.app.scheduler.monthly_audit import execute_monthly_audit
from backend.app.scheduler.scheduler_manager import scheduler_manager
from backend.app.scheduler.weekly_monitor import execute_weekly_monitoring
from backend.app.schemas.api_schemas import (
    ActionStatusUpdate,
    CompanyContextUpdate,
    CompanyCreate,
    CompetitorCreate,
    CrawlRequest,
    GeminiSettingsUpdate,
    InterviewAnswerSubmit,
    ProfileUpdate,
    RankingWeightsUpdate,
    SchedulerConfigUpdate,
    SourceApprovalUpdate,
    SourceCreate,
)
from backend.app.services.ai_provider import AIProvider
from backend.app.services.intelligence_service import (
    add_custom_source,
    create_or_get_company,
    generate_and_save_brief,
    ingest_internal_upload,
    run_company_research_pipeline,
    run_monitoring_crawl,
    run_monthly_source_audit,
    submit_interview_answer,
    sync_profile_from_interview,
    update_company_context_and_reassess,
)
from backend.app.utils.crawler import check_source_health_status

router = APIRouter(prefix="/api", tags=["Signal Stack AI"])


def _get_company_or_404(db: Session, company_id: int) -> Company:
    comp = db.query(Company).filter(Company.id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail=f"Company {company_id} not found.")
    return comp


def _summarize_analytics(recs: List[IntelligenceSignal]) -> Dict[str, Any]:
    if not recs:
        return {
            "total_signals": 0,
            "by_category": {"CUSTOMERS": 0, "COMPETITORS": 0, "MARKET": 0, "INTERNAL": 0},
            "by_priority": {"HIGH": 0, "MEDIUM": 0, "LOW": 0},
            "by_polarity": {"OPPORTUNITY": 0, "THREAT": 0, "NEUTRAL": 0},
            "by_sentiment": {"Positive": 0, "Neutral": 0, "Negative": 0},
            "internal_themes": {},
            "high_priority_count": 0,
            "opportunity_count": 0,
            "threat_count": 0,
            "average_score": 0.0,
            "dimension_averages": {
                "source_reliability": 0.0,
                "evidence_strength": 0.0,
                "strategic_relevance": 0.0,
                "business_impact": 0.0,
                "urgency_score": 0.0,
                "recency_score": 0.0,
                "novelty_score": 0.0,
            },
            "sentiment_trend": [],
        }

    df = pd.DataFrame(
        [
            {
                "category": r.category,
                "priority_tier": r.priority_tier,
                "signal_polarity": r.signal_polarity,
                "sentiment_label": r.sentiment_label,
                "sentiment_score": r.sentiment_score,
                "total_score": r.total_score,
                "internal_theme": r.internal_theme,
                "source_reliability": r.source_reliability,
                "evidence_strength": r.evidence_strength,
                "strategic_relevance": r.strategic_relevance,
                "business_impact": r.business_impact,
                "urgency_score": r.urgency_score,
                "recency_score": r.recency_score,
                "novelty_score": r.novelty_score,
                "date": r.discovered_at.strftime("%Y-%m-%d") if r.discovered_at else "Unknown",
            }
            for r in recs
        ]
    )

    by_cat = {cat: int((df["category"] == cat).sum()) for cat in ("CUSTOMERS", "COMPETITORS", "MARKET", "INTERNAL")}
    by_prio = {p: int((df["priority_tier"] == p).sum()) for p in ("HIGH", "MEDIUM", "LOW")}
    by_pol = {p: int((df["signal_polarity"] == p).sum()) for p in ("OPPORTUNITY", "THREAT", "NEUTRAL")}
    by_sent = {s: int((df["sentiment_label"] == s).sum()) for s in ("Positive", "Neutral", "Negative")}

    internal_df = df[df["internal_theme"].notna()]
    internal_themes = internal_df["internal_theme"].value_counts().to_dict() if not internal_df.empty else {}

    dim_cols = [
        "source_reliability",
        "evidence_strength",
        "strategic_relevance",
        "business_impact",
        "urgency_score",
        "recency_score",
        "novelty_score",
    ]
    dim_avgs = {c: round(float(df[c].mean()), 1) for c in dim_cols}

    trend_grouped = df.groupby("date").agg(
        avg_sentiment=("sentiment_score", "mean"),
        signals_count=("total_score", "count"),
        avg_score=("total_score", "mean"),
    ).reset_index().sort_values("date")
    sentiment_trend = [
        {
            "date": row["date"],
            "avg_sentiment": round(float(row["avg_sentiment"]), 2),
            "signals_count": int(row["signals_count"]),
            "avg_score": round(float(row["avg_score"]), 1),
        }
        for _, row in trend_grouped.iterrows()
    ]

    return {
        "total_signals": int(len(df)),
        "by_category": by_cat,
        "by_priority": by_prio,
        "by_polarity": by_pol,
        "by_sentiment": by_sent,
        "internal_themes": {str(k): int(v) for k, v in internal_themes.items()},
        "high_priority_count": by_prio["HIGH"],
        "opportunity_count": by_pol["OPPORTUNITY"],
        "threat_count": by_pol["THREAT"],
        "average_score": round(float(df["total_score"].mean()), 1),
        "dimension_averages": dim_avgs,
        "sentiment_trend": sentiment_trend,
    }


@router.get("/system/status")
def system_status(db: Session = Depends(get_db)) -> Dict[str, Any]:
    ai = AIProvider()
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "ai_mode": ai.active_mode,
        "gemini_configured": ai.is_llm_configured,
        "gemini_model": settings.gemini_model,
        "companies_count": db.query(Company).count(),
        "total_signals_count": db.query(IntelligenceSignal).count(),
        "total_sources_count": db.query(IntelligenceSource).count(),
        "scheduler_jobs": scheduler_manager.get_jobs_snapshot(),
    }


@router.post("/settings/gemini")
def update_gemini_settings(payload: GeminiSettingsUpdate) -> Dict[str, Any]:
    set_runtime_gemini_config(api_key=payload.gemini_api_key, model=payload.gemini_model)
    ai = AIProvider()
    return {"ai_mode": ai.active_mode, "gemini_configured": ai.is_llm_configured, "gemini_model": ai.model}


@router.post("/settings/gemini/test")
def test_gemini_settings() -> Dict[str, Any]:
    return AIProvider().test_connection()


@router.get("/settings/weights")
def get_weights() -> Dict[str, float]:
    return get_runtime_weights()


@router.put("/settings/weights")
def put_weights(payload: RankingWeightsUpdate) -> Dict[str, float]:
    return update_runtime_weights(payload.model_dump())


@router.get("/companies")
def list_companies(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    companies = db.query(Company).order_by(Company.created_at.asc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "website": c.website,
            "industry": c.industry,
            "business_context": c.business_context,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in companies
    ]


@router.post("/companies")
def create_company(payload: CompanyCreate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        comp = create_or_get_company(
            db,
            name=payload.name,
            website=payload.website,
            business_context=payload.business_context or "",
            auto_research=payload.auto_research,
        )
        return {
            "id": comp.id,
            "name": comp.name,
            "website": comp.website,
            "industry": comp.industry,
            "business_context": comp.business_context,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/companies/{company_id}")
def delete_company(company_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    db.delete(comp)
    db.commit()
    return {"deleted": True}


@router.post("/companies/{company_id}/research")
def trigger_research(company_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    res = run_company_research_pipeline(db, comp)
    return {
        "company_id": comp.id,
        "industry": res["industry"],
        "meta": res["research_meta"],
        "competitors_count": len(res.get("competitors", [])),
    }


@router.patch("/companies/{company_id}/context")
def update_context(company_id: int, payload: CompanyContextUpdate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    return update_company_context_and_reassess(
        db,
        comp,
        industry=payload.industry,
        business_context=payload.business_context,
        reassess_sources=payload.reassess_sources,
    )


@router.get("/companies/{company_id}/overview")
def get_company_overview(company_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    sources = db.query(IntelligenceSource).filter(IntelligenceSource.company_id == comp.id).all()
    approved = [s for s in sources if s.approval_status == "APPROVED"]
    active = [s for s in approved if s.monitoring_status == "ACTIVE" and s.health_status in {"HEALTHY", "UNKNOWN"}]
    failed = [s for s in sources if s.health_status in {"DEAD", "BLOCKED", "DEGRADED"}]

    health_counts = defaultdict(int)
    for s in sources:
        health_counts[s.health_status] += 1

    recs = (
        db.query(IntelligenceSignal)
        .filter(IntelligenceSignal.company_id == comp.id)
        .order_by(IntelligenceSignal.total_score.desc())
        .all()
    )
    analytics = _summarize_analytics(recs)

    last_crawl = (
        db.query(AuditLog)
        .filter(AuditLog.company_id == comp.id, AuditLog.event_type == "MONITORING_CRAWL")
        .order_by(AuditLog.created_at.desc())
        .first()
    )
    jobs = scheduler_manager.get_jobs_snapshot()
    next_run = next((j["next_run_at"] for j in jobs if j["job_key"] == "weekly_brief_job"), None)

    competitors_count = db.query(Competitor).filter(Competitor.company_id == comp.id).count()
    briefs_count = db.query(IntelligenceBrief).filter(IntelligenceBrief.company_id == comp.id).count()
    interview_total = db.query(InterviewQuestion).filter(InterviewQuestion.company_id == comp.id).count()
    interview_answered = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.company_id == comp.id)
        .all()
    )
    answered_cnt = sum(1 for q in interview_answered if q.answer is not None)

    return {
        "company_id": comp.id,
        "company_name": comp.name,
        "website": comp.website,
        "industry": comp.industry,
        "business_context": comp.business_context,
        "total_sources": len(sources),
        "total_approved_sources": len(approved),
        "active_sources": len(active),
        "failed_sources": len(failed),
        "source_health_breakdown": dict(health_counts),
        "competitors_count": competitors_count,
        "briefs_count": briefs_count,
        "interview_progress": {"answered": answered_cnt, "total": interview_total},
        "signals_collected": analytics["total_signals"],
        "high_priority_developments": analytics["high_priority_count"],
        "opportunities": analytics["opportunity_count"],
        "risks": analytics["threat_count"],
        "last_monitoring_run": last_crawl.created_at.isoformat() if last_crawl else None,
        "next_scheduled_run": next_run,
        "analytics": analytics,
        "recent_developments": [
            {
                "id": r.id,
                "title": r.title,
                "category": r.category,
                "signal_polarity": r.signal_polarity,
                "priority_tier": r.priority_tier,
                "total_score": r.total_score,
                "source_name": r.source_name,
                "source_url": r.source_url,
                "discovered_at": r.discovered_at.isoformat() if r.discovered_at else None,
            }
            for r in recs[:8]
        ],
    }


@router.get("/companies/{company_id}/profile")
def get_profile(company_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    p = comp.profile
    comps = db.query(Competitor).filter(Competitor.company_id == comp.id).order_by(Competitor.id.asc()).all()
    return {
        "company": {
            "id": comp.id,
            "name": comp.name,
            "website": comp.website,
            "industry": comp.industry,
            "business_context": comp.business_context,
        },
        "profile": {
            "overview": p.overview if p else "",
            "industry": p.industry if p else comp.industry,
            "business_model": p.business_model if p else "",
            "positioning": p.positioning if p else "",
            "products_services": p.products_services if p else [],
            "target_customers": p.target_customers if p else [],
            "verified_facts": p.verified_facts if p else [],
            "ai_interpretations": p.ai_interpretations if p else [],
            "unverified_assumptions": p.unverified_assumptions if p else [],
            "strategic_priorities": p.strategic_priorities if p else [],
            "raw_research_meta": p.raw_research_meta if p else {},
            "updated_at": p.updated_at.isoformat() if p and p.updated_at else None,
        },
        "competitors": [
            {
                "id": c.id,
                "name": c.name,
                "website": c.website,
                "competitor_type": c.competitor_type,
                "why_it_matters": c.why_it_matters,
                "monitoring_focus": c.monitoring_focus,
            }
            for c in comps
        ],
    }


@router.put("/companies/{company_id}/profile")
def update_profile(company_id: int, payload: ProfileUpdate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    if not comp.profile:
        raise HTTPException(status_code=404, detail="Profile not initialized.")
    for field, val in payload.model_dump(exclude_none=True).items():
        setattr(comp.profile, field, val)
        if field == "industry":
            comp.industry = val
    db.commit()
    return {"updated": True}


@router.post("/companies/{company_id}/profile/sync-interview")
def sync_profile_interview(company_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    res = sync_profile_from_interview(db, comp)
    db.commit()
    return res


@router.get("/companies/{company_id}/interview")
def get_interview(company_id: int, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    _get_company_or_404(db, company_id)
    qs = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.company_id == company_id)
        .order_by(InterviewQuestion.question_order.asc())
        .all()
    )
    return [
        {
            "id": q.id,
            "question_order": q.question_order,
            "topic": q.topic,
            "question_text": q.question_text,
            "rationale": q.rationale,
            "is_followup": q.is_followup,
            "answer_text": q.answer.answer_text if q.answer else "",
            "is_skipped": q.answer.is_skipped if q.answer else False,
            "answered": q.answer is not None,
            "answered_at": q.answer.answered_at.isoformat() if q.answer and q.answer.answered_at else None,
        }
        for q in qs
    ]


@router.post("/companies/{company_id}/interview/answer")
def answer_interview(company_id: int, payload: InterviewAnswerSubmit, db: Session = Depends(get_db)) -> Dict[str, Any]:
    _get_company_or_404(db, company_id)
    try:
        return submit_interview_answer(db, payload.question_id, payload.answer_text, payload.is_skipped)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/companies/{company_id}/competitors")
def list_competitors(company_id: int, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    _get_company_or_404(db, company_id)
    comps = db.query(Competitor).filter(Competitor.company_id == company_id).order_by(Competitor.id.asc()).all()
    comp_signals = (
        db.query(IntelligenceSignal)
        .filter(IntelligenceSignal.company_id == company_id, IntelligenceSignal.category == "COMPETITORS")
        .all()
    )
    out = []
    for c in comps:
        related_count = sum(
            1 for s in comp_signals if c.name.lower() in f"{s.title} {s.source_name} {s.raw_content}".lower()
        )
        out.append(
            {
                "id": c.id,
                "name": c.name,
                "website": c.website,
                "competitor_type": c.competitor_type,
                "why_it_matters": c.why_it_matters,
                "monitoring_focus": c.monitoring_focus,
                "signals_count": related_count,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
        )
    return out


@router.post("/companies/{company_id}/competitors")
def create_competitor(company_id: int, payload: CompetitorCreate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    _get_company_or_404(db, company_id)
    existing = (
        db.query(Competitor)
        .filter(Competitor.company_id == company_id, Competitor.name.ilike(payload.name.strip()))
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Competitor already exists.")
    c = Competitor(
        company_id=company_id,
        name=payload.name.strip(),
        website=(payload.website or "").strip(),
        competitor_type=payload.competitor_type,
        why_it_matters=payload.why_it_matters,
        monitoring_focus=payload.monitoring_focus,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "name": c.name}


@router.delete("/competitors/{competitor_id}")
def delete_competitor(competitor_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = db.query(Competitor).filter(Competitor.id == competitor_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Competitor not found.")
    db.delete(comp)
    db.commit()
    return {"deleted": True}


@router.get("/companies/{company_id}/sources")
def list_sources(company_id: int, category: Optional[str] = None, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    _get_company_or_404(db, company_id)
    q = db.query(IntelligenceSource).filter(IntelligenceSource.company_id == company_id)
    if category and category != "ALL":
        q = q.filter(IntelligenceSource.category == category)
    sources = q.order_by(IntelligenceSource.relevance_score.desc()).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "url": s.url,
            "category": s.category,
            "source_type": s.source_type,
            "reason_for_inclusion": s.reason_for_inclusion,
            "credibility_score": s.credibility_score,
            "relevance_score": s.relevance_score,
            "update_frequency": s.update_frequency,
            "approval_status": s.approval_status,
            "monitoring_status": s.monitoring_status,
            "health_status": s.health_status,
            "last_checked": s.last_checked.isoformat() if s.last_checked else None,
            "last_successful_crawl": s.last_successful_crawl.isoformat() if s.last_successful_crawl else None,
        }
        for s in sources
    ]


@router.post("/companies/{company_id}/sources")
def create_source(company_id: int, payload: SourceCreate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    _get_company_or_404(db, company_id)
    try:
        src = add_custom_source(
            db,
            company_id=company_id,
            name=payload.name,
            url=payload.url,
            category=payload.category,
            source_type=payload.source_type,
            reason_for_inclusion=payload.reason_for_inclusion,
            credibility_score=payload.credibility_score,
            approval_status=payload.approval_status,
        )
        return {"id": src.id, "name": src.name, "url": src.url, "approval_status": src.approval_status}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/sources/{source_id}/approval")
def set_source_approval(source_id: int, payload: SourceApprovalUpdate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    src = db.query(IntelligenceSource).filter(IntelligenceSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Source not found.")
    src.approval_status = payload.approval_status
    if payload.monitoring_status:
        src.monitoring_status = payload.monitoring_status
    elif payload.approval_status == "APPROVED":
        src.monitoring_status = "ACTIVE"
    elif payload.approval_status == "REJECTED":
        src.monitoring_status = "DISABLED"
    db.commit()
    return {"id": src.id, "approval_status": src.approval_status, "monitoring_status": src.monitoring_status}


@router.post("/sources/{source_id}/health")
def check_single_source_health(source_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    src = db.query(IntelligenceSource).filter(IntelligenceSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Source not found.")
    if src.category == "INTERNAL":
        return {"health_status": "HEALTHY", "recommendation": "Internal uploaded source."}
    res = check_source_health_status(src.url, src.source_type)
    src.health_status = res["health_status"]
    db.commit()
    return res


@router.get("/sources/{source_id}/history")
def source_history(source_id: int, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = (
        db.query(CrawlHistory)
        .filter(CrawlHistory.source_id == source_id)
        .order_by(CrawlHistory.crawled_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": h.id,
            "status": h.status,
            "http_status": h.http_status,
            "items_found": h.items_found,
            "items_saved": h.items_saved,
            "error_message": h.error_message,
            "crawled_at": h.crawled_at.isoformat() if h.crawled_at else None,
        }
        for h in rows
    ]


@router.delete("/sources/{source_id}")
def delete_source(source_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    src = db.query(IntelligenceSource).filter(IntelligenceSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Source not found.")
    db.delete(src)
    db.commit()
    return {"deleted": True}


@router.post("/companies/{company_id}/internal-upload")
async def upload_internal_doc(
    company_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    raw_bytes = await file.read()
    try:
        return ingest_internal_upload(db, comp, file.filename or "upload.txt", raw_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/companies/{company_id}/documents")
def list_internal_docs(company_id: int, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    _get_company_or_404(db, company_id)
    docs = (
        db.query(InternalDocument)
        .filter(InternalDocument.company_id == company_id)
        .order_by(InternalDocument.uploaded_at.desc())
        .all()
    )
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "file_type": d.file_type,
            "file_size_bytes": d.file_size_bytes,
            "extracted_signals_count": d.extracted_signals_count,
            "extracted_summary": d.extracted_summary,
            "theme_breakdown": d.theme_breakdown or {},
            "uploaded_at": d.uploaded_at.isoformat() if d.uploaded_at else None,
        }
        for d in docs
    ]


@router.post("/companies/{company_id}/crawl")
def trigger_crawl(company_id: int, payload: CrawlRequest | None = None, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    max_s = payload.max_sources if payload else 20
    cats = payload.categories if payload else None
    return run_monitoring_crawl(db, comp, max_sources=max_s, categories=cats)


@router.get("/companies/{company_id}/signals")
def list_signals(
    company_id: int,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    polarity: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    _get_company_or_404(db, company_id)
    q = db.query(IntelligenceSignal).filter(IntelligenceSignal.company_id == company_id)
    if category and category != "ALL":
        q = q.filter(IntelligenceSignal.category == category)
    if priority and priority != "ALL":
        q = q.filter(IntelligenceSignal.priority_tier == priority)
    if polarity and polarity != "ALL":
        q = q.filter(IntelligenceSignal.signal_polarity == polarity)

    recs = q.order_by(IntelligenceSignal.total_score.desc(), IntelligenceSignal.discovered_at.desc()).all()
    if search and search.strip():
        needle = search.strip().lower()
        recs = [
            r
            for r in recs
            if needle in f"{r.title} {r.what_happened} {r.source_name} {r.business_area} {r.evidence_snippet}".lower()
        ]

    return [
        {
            "id": r.id,
            "category": r.category,
            "title": r.title,
            "source_name": r.source_name,
            "source_url": r.source_url,
            "published_at": r.published_at.isoformat() if r.published_at else None,
            "discovered_at": r.discovered_at.isoformat() if r.discovered_at else None,
            "what_happened": r.what_happened,
            "evidence_snippet": r.evidence_snippet,
            "is_verified": r.is_verified,
            "verification_status": r.verification_status,
            "why_it_matters": r.why_it_matters,
            "business_area": r.business_area,
            "signal_polarity": r.signal_polarity,
            "urgency_level": r.urgency_level,
            "potential_impact": r.potential_impact,
            "recommended_action": r.recommended_action,
            "internal_theme": r.internal_theme,
            "sentiment_label": r.sentiment_label,
            "sentiment_score": r.sentiment_score,
            "total_score": r.total_score,
            "priority_tier": r.priority_tier,
            "score_explanation": r.score_explanation,
            "dimensions": {
                "source_reliability": r.source_reliability,
                "evidence_strength": r.evidence_strength,
                "strategic_relevance": r.strategic_relevance,
                "business_impact": r.business_impact,
                "urgency_score": r.urgency_score,
                "recency_score": r.recency_score,
                "novelty_score": r.novelty_score,
            },
        }
        for r in recs
    ]


@router.post("/companies/{company_id}/briefs/generate")
def create_brief(company_id: int, period_label: Optional[str] = None, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    brief = generate_and_save_brief(db, comp, period_label=period_label)
    return {
        "id": brief.id,
        "title": brief.title,
        "period_label": brief.period_label,
        "pdf_path": brief.pdf_path,
        "created_at": brief.created_at.isoformat() if brief.created_at else None,
    }


@router.get("/companies/{company_id}/briefs")
def list_briefs(company_id: int, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    _get_company_or_404(db, company_id)
    briefs = (
        db.query(IntelligenceBrief)
        .filter(IntelligenceBrief.company_id == company_id)
        .order_by(IntelligenceBrief.created_at.desc())
        .all()
    )
    return [
        {
            "id": b.id,
            "title": b.title,
            "period_label": b.period_label,
            "executive_summary": b.executive_summary,
            "html_content": b.html_content,
            "email_text": b.email_text,
            "pdf_path": b.pdf_path,
            "structured_payload": b.structured_payload,
            "is_saved": b.is_saved,
            "created_at": b.created_at.isoformat() if b.created_at else None,
            "actions": [
                {
                    "id": a.id,
                    "action_title": a.action_title,
                    "rationale": a.rationale,
                    "owner_area": a.owner_area,
                    "priority": a.priority,
                    "status": a.status,
                    "source_url": a.source_url,
                }
                for a in b.actions
            ],
        }
        for b in briefs
    ]


@router.get("/briefs/{brief_id}/pdf")
def download_brief_pdf(brief_id: int, db: Session = Depends(get_db)):
    brief = db.query(IntelligenceBrief).filter(IntelligenceBrief.id == brief_id).first()
    if not brief or not brief.pdf_path or not Path(brief.pdf_path).exists():
        raise HTTPException(status_code=404, detail="Brief PDF not found.")
    return FileResponse(brief.pdf_path, media_type="application/pdf", filename=Path(brief.pdf_path).name)


@router.patch("/actions/{action_id}")
def update_action_status(action_id: int, payload: ActionStatusUpdate, db: Session = Depends(get_db)) -> Dict[str, Any]:
    act = db.query(RecommendedAction).filter(RecommendedAction.id == action_id).first()
    if not act:
        raise HTTPException(status_code=404, detail="Action not found.")
    act.status = payload.status
    db.commit()
    return {"id": act.id, "status": act.status}


@router.post("/companies/{company_id}/audit")
def trigger_company_audit(company_id: int, db: Session = Depends(get_db)) -> Dict[str, Any]:
    comp = _get_company_or_404(db, company_id)
    return run_monthly_source_audit(db, comp)


@router.get("/companies/{company_id}/health-reports")
def list_health_reports(company_id: int, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    _get_company_or_404(db, company_id)
    reports = (
        db.query(SourceHealthReport)
        .filter(SourceHealthReport.company_id == company_id)
        .order_by(SourceHealthReport.created_at.desc())
        .limit(10)
        .all()
    )
    return [
        {
            "id": r.id,
            "total_sources_checked": r.total_sources_checked,
            "healthy_count": r.healthy_count,
            "degraded_count": r.degraded_count,
            "dead_count": r.dead_count,
            "blocked_count": r.blocked_count,
            "inactive_count": r.inactive_count,
            "duplicate_urls_count": r.duplicate_urls_count,
            "recommendations": r.recommendations,
            "source_details": r.source_details,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in reports
    ]


@router.post("/automation/weekly-run")
def manual_weekly_run(company_id: Optional[int] = None) -> Dict[str, Any]:
    return execute_weekly_monitoring(company_id=company_id)


@router.post("/automation/monthly-audit")
def manual_monthly_audit(company_id: Optional[int] = None) -> Dict[str, Any]:
    return execute_monthly_audit(company_id=company_id)


@router.post("/automation/configure")
def configure_scheduler(payload: SchedulerConfigUpdate) -> Dict[str, Any]:
    scheduler_manager.start(
        timezone_str=payload.timezone,
        weekly_day=payload.weekly_brief_day,
        weekly_hour=payload.weekly_brief_hour,
        weekly_minute=payload.weekly_brief_minute,
        monthly_day=payload.monthly_audit_day,
        monthly_hour=payload.monthly_audit_hour,
    )
    return {"configured": True, "jobs": scheduler_manager.get_jobs_snapshot()}


@router.get("/audit-logs")
def get_audit_logs(company_id: Optional[int] = None, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    q = db.query(AuditLog)
    if company_id is not None:
        q = q.filter(AuditLog.company_id == company_id)
    logs = q.order_by(AuditLog.created_at.desc()).limit(60).all()
    return [
        {
            "id": l.id,
            "company_id": l.company_id,
            "event_type": l.event_type,
            "status": l.status,
            "details": l.details,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]
