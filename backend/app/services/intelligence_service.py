"""Core orchestration services linking database, AI engine, crawler, ranking, and briefs."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.app.core.config import PROJECT_ROOT
from backend.app.models.entities import (
    AuditLog,
    Company,
    CompanyProfile,
    Competitor,
    CrawlHistory,
    IntelligenceBrief,
    IntelligenceSignal,
    IntelligenceSource,
    InternalDocument,
    InterviewAnswer,
    InterviewQuestion,
    RecommendedAction,
    SourceHealthReport,
)
from backend.app.services.brief_engine import generate_monday_brief
from backend.app.services.company_research import research_company
from backend.app.services.document_service import parse_internal_document
from backend.app.services.interview_engine import generate_adaptive_followup, generate_initial_interview_questions
from backend.app.services.ranking_engine import score_intelligence_signal
from backend.app.services.signal_analyzer import analyze_collected_signal
from backend.app.services.source_discovery import discover_sources_for_company
from backend.app.utils.crawler import check_source_health_status, crawl_url
from backend.app.utils.deduplication import check_duplicate_or_changed, compute_content_hash
from backend.app.utils.pdf_export import export_brief_to_pdf
from backend.app.utils.source_validator import assess_source_credibility, validate_public_url


def _log_audit(db: Session, company_id: Optional[int], event_type: str, status: str, details: str) -> None:
    db.add(AuditLog(company_id=company_id, event_type=event_type, status=status, details=details))


def _company_keywords(company: Company) -> List[str]:
    kws = [company.name]
    if company.industry:
        kws.extend([w for w in company.industry.split() if len(w) > 3])
    if company.profile:
        for p in (company.profile.products_services or [])[:5]:
            kws.extend([w for w in str(p).split() if len(w) > 4][:2])
    for comp in company.competitors[:6]:
        kws.append(comp.name)
    return list(dict.fromkeys(kws))


def create_or_get_company(
    db: Session,
    name: str,
    website: str,
    business_context: str = "",
    auto_research: bool = True,
) -> Company:
    """Register a company, run initial research, build interview & Signal Stack sources."""
    ok, clean_url, err = validate_public_url(website, resolve_dns=False)
    if not ok:
        raise ValueError(err or "Invalid public website URL.")

    existing = db.query(Company).filter(Company.name.ilike(name.strip())).first()
    if existing:
        return existing

    company = Company(
        name=name.strip(),
        website=clean_url,
        business_context=(business_context or "").strip(),
    )
    db.add(company)
    db.flush()

    if auto_research:
        run_company_research_pipeline(db, company)
    else:
        db.add(CompanyProfile(company_id=company.id, overview=f"{company.name} ({company.website})"))

    _log_audit(db, company.id, "COMPANY_CREATED", "SUCCESS", f"Created company {company.name} ({clean_url})")
    db.commit()
    db.refresh(company)
    return company


def run_company_research_pipeline(db: Session, company: Company) -> Dict[str, Any]:
    """Execute website + sitemap + search research, populate profile, competitors, 10 questions, and Signal Stack."""
    res = research_company(company.name, company.website, company.business_context or "")
    company.industry = res["industry"]

    profile = db.query(CompanyProfile).filter(CompanyProfile.company_id == company.id).first()
    if profile is None:
        profile = CompanyProfile(company_id=company.id)
        db.add(profile)

    profile.overview = res["overview"]
    profile.industry = res["industry"]
    profile.business_model = res["business_model"]
    profile.positioning = res["positioning"]
    profile.products_services = res["products_services"]
    profile.target_customers = res["target_customers"]
    profile.verified_facts = res["verified_facts"]
    profile.ai_interpretations = res["ai_interpretations"]
    profile.unverified_assumptions = res["unverified_assumptions"]
    profile.strategic_priorities = res["strategic_priorities"]
    profile.raw_research_meta = res.get("research_meta", {})

    # Persist discovered competitors
    existing_comps = {c.name.lower() for c in db.query(Competitor).filter(Competitor.company_id == company.id).all()}
    comp_names: List[str] = []
    for comp in res.get("competitors", []):
        cname = str(comp.get("name", "")).strip()
        if not cname or cname.lower() in existing_comps:
            continue
        existing_comps.add(cname.lower())
        comp_names.append(cname)
        db.add(
            Competitor(
                company_id=company.id,
                name=cname,
                website=comp.get("website") or "",
                competitor_type=comp.get("competitor_type") or "Direct",
                why_it_matters=comp.get("why_it_matters") or "",
                monitoring_focus=comp.get("monitoring_focus") or "Pricing, launches, partnerships, positioning, expansion, reviews",
            )
        )

    # Generate 10 adaptive interview questions if none exist yet
    existing_qs = db.query(InterviewQuestion).filter(InterviewQuestion.company_id == company.id).count()
    if existing_qs == 0:
        questions = generate_initial_interview_questions(
            company_name=company.name,
            industry=res["industry"],
            business_model=res["business_model"],
            products_services=res["products_services"],
            target_customers=res["target_customers"],
            competitors=comp_names,
        )
        for q in questions:
            db.add(
                InterviewQuestion(
                    company_id=company.id,
                    question_order=q["question_order"],
                    topic=q["topic"],
                    question_text=q["question_text"],
                    rationale=q["rationale"],
                    is_followup=q["is_followup"],
                )
            )

    # Discover Signal Stack candidate sources
    discovered = discover_sources_for_company(
        company_name=company.name,
        website=company.website,
        industry=res["industry"],
        competitors=res.get("competitors", []),
        discovered_rss_links=res.get("discovered_rss_links", []),
        discovered_internal_links=res.get("discovered_internal_links", []),
        business_context=company.business_context or "",
    )
    existing_urls = {s.url for s in db.query(IntelligenceSource).filter(IntelligenceSource.company_id == company.id).all()}
    for src in discovered:
        if src["url"] in existing_urls:
            continue
        existing_urls.add(src["url"])
        # Official site, discovered sitemap/RSS, and Google News RSS feeds auto-approve for monitoring;
        # third-party forums/blogs start as PENDING unless approved by user.
        auto_approve = (
            src["url"].rstrip("/") == company.website.rstrip("/")
            or src["source_type"] in {"rss", "google_news_rss", "sitemap"}
        )
        db.add(
            IntelligenceSource(
                company_id=company.id,
                name=src["name"],
                url=src["url"],
                category=src["category"],
                source_type=src["source_type"],
                reason_for_inclusion=src["reason_for_inclusion"],
                credibility_score=src["credibility_score"],
                relevance_score=src["relevance_score"],
                update_frequency=src["update_frequency"],
                approval_status="APPROVED" if auto_approve else "PENDING",
                monitoring_status="ACTIVE",
                health_status="UNKNOWN",
            )
        )

    _log_audit(
        db,
        company.id,
        "COMPANY_RESEARCH",
        "SUCCESS",
        f"Researched {company.name}: {len(comp_names)} competitors, {len(discovered)} sources discovered.",
    )
    db.commit()
    return res


def update_company_context_and_reassess(
    db: Session,
    company: Company,
    industry: Optional[str] = None,
    business_context: Optional[str] = None,
    reassess_sources: bool = True,
) -> Dict[str, Any]:
    """Update a company's business context and dynamically reassess its Signal Stack."""
    if industry is not None:
        company.industry = industry.strip()
        if company.profile:
            company.profile.industry = industry.strip()
    if business_context is not None:
        company.business_context = business_context.strip()

    reassessed = 0
    if reassess_sources:
        context_tokens = {
            t.lower()
            for t in f"{company.industry or ''} {company.business_context or ''}".split()
            if len(t) > 3
        }
        sources = db.query(IntelligenceSource).filter(IntelligenceSource.company_id == company.id).all()
        for src in sources:
            text = f"{src.name} {src.reason_for_inclusion} {src.url}".lower()
            overlap = sum(1 for tok in context_tokens if tok in text)
            base = 65.0 if src.url.rstrip("/") != company.website.rstrip("/") else 92.0
            src.relevance_score = min(98.0, base + overlap * 7.5)
            reassessed += 1

        # Re-score stored signals against new business context
        kw_list = _company_keywords(company) + list(context_tokens)[:8]
        for sig in db.query(IntelligenceSignal).filter(IntelligenceSignal.company_id == company.id).all():
            scores = score_intelligence_signal(
                title=sig.title,
                content=sig.raw_content,
                company_name=company.name,
                company_keywords=kw_list,
                category=sig.category,
                source_credibility=sig.source_reliability,
                published_at=sig.published_at,
                discovered_at=sig.discovered_at,
                is_changed=sig.is_changed,
                evidence_snippet=sig.evidence_snippet,
                signal_polarity=sig.signal_polarity,
            )
            for k, v in scores.items():
                setattr(sig, k, v)

    _log_audit(
        db,
        company.id,
        "CONTEXT_REASSESSMENT",
        "SUCCESS",
        f"Updated context for {company.name}; reassessed {reassessed} sources & signals.",
    )
    db.commit()
    return {"company_id": company.id, "reassessed_sources": reassessed, "industry": company.industry, "business_context": company.business_context}


def submit_interview_answer(
    db: Session,
    question_id: int,
    answer_text: str,
    is_skipped: bool = False,
) -> Dict[str, Any]:
    """Save or edit an interview answer, update profile, and generate adaptive follow-up if warranted."""
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise ValueError("Interview question not found.")

    ans = db.query(InterviewAnswer).filter(InterviewAnswer.question_id == question.id).first()
    is_edit = ans is not None
    if ans is None:
        ans = InterviewAnswer(question_id=question.id)
        db.add(ans)

    ans.answer_text = "" if is_skipped else (answer_text or "").strip()
    ans.is_skipped = bool(is_skipped)
    ans.answered_at = datetime.now(timezone.utc)
    db.flush()

    company = db.query(Company).filter(Company.id == question.company_id).first()
    if company and company.profile:
        sync_profile_from_interview(db, company)

    # Generate adaptive follow-up only on new substantive answers, up to 12 total questions
    followup_created = None
    all_questions = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.company_id == question.company_id)
        .order_by(InterviewQuestion.question_order.asc())
        .all()
    )
    if company and not is_edit and not is_skipped and len(ans.answer_text) >= 25 and len(all_questions) < 12:
        answered_qa = [
            {"topic": q.topic, "answer_text": q.answer.answer_text}
            for q in all_questions
            if q.answer and not q.answer.is_skipped and q.answer.answer_text
        ]
        followup = generate_adaptive_followup(
            company_name=company.name,
            industry=company.industry or "Business",
            answered_qa=answered_qa,
            existing_questions=[q.question_text for q in all_questions],
        )
        if followup and followup.get("question_text"):
            next_order = max(q.question_order for q in all_questions) + 1
            fq = InterviewQuestion(
                company_id=company.id,
                question_order=next_order,
                topic=followup["topic"],
                question_text=followup["question_text"],
                rationale=followup["rationale"],
                is_followup=True,
            )
            db.add(fq)
            db.flush()
            followup_created = fq.question_text

    db.commit()
    return {"question_id": question.id, "saved": True, "edited": is_edit, "followup_created": followup_created}


def sync_profile_from_interview(db: Session, company: Company) -> Dict[str, Any]:
    """Update CompanyProfile structured fields from all saved founder interview answers."""
    if not company.profile:
        return {"updated": False}
    qs = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.company_id == company.id)
        .order_by(InterviewQuestion.question_order.asc())
        .all()
    )
    base_facts = [f for f in (company.profile.verified_facts or []) if not f.startswith("Leadership Interview (")]
    priorities = list(company.profile.strategic_priorities or [])
    for q in qs:
        if q.answer and not q.answer.is_skipped and q.answer.answer_text:
            base_facts.append(f"Leadership Interview ({q.topic}): {q.answer.answer_text[:280]}")
            if q.topic == "Growth Priorities":
                if q.answer.answer_text[:160] not in priorities:
                    priorities.insert(0, q.answer.answer_text[:160])
            elif q.topic == "Primary Revenue Streams":
                company.profile.business_model = f"Confirmed by leadership: {q.answer.answer_text[:260]}"
            elif q.topic == "Competitive Advantages":
                company.profile.positioning = f"{company.profile.positioning} | Edge: {q.answer.answer_text[:180]}"

    company.profile.verified_facts = base_facts
    company.profile.strategic_priorities = priorities[:6]
    db.flush()
    return {"updated": True, "facts_count": len(base_facts)}


def add_custom_source(
    db: Session,
    company_id: int,
    name: str,
    url: str,
    category: str,
    source_type: str = "webpage",
    reason_for_inclusion: str = "",
    credibility_score: float = 75.0,
    approval_status: str = "APPROVED",
) -> IntelligenceSource:
    ok, clean_url, err = validate_public_url(url, resolve_dns=False)
    if not ok:
        raise ValueError(err or "Invalid public source URL.")

    existing = (
        db.query(IntelligenceSource)
        .filter(IntelligenceSource.company_id == company_id, IntelligenceSource.url == clean_url)
        .first()
    )
    if existing:
        existing.approval_status = approval_status
        existing.monitoring_status = "ACTIVE" if approval_status == "APPROVED" else "PAUSED"
        db.commit()
        return existing

    src = IntelligenceSource(
        company_id=company_id,
        name=name.strip(),
        url=clean_url,
        category=category,
        source_type=source_type,
        reason_for_inclusion=reason_for_inclusion or "Manually added intelligence source.",
        credibility_score=credibility_score or assess_source_credibility(clean_url, source_type),
        relevance_score=85.0,
        approval_status=approval_status,
        monitoring_status="ACTIVE" if approval_status == "APPROVED" else "PAUSED",
        health_status="UNKNOWN",
    )
    db.add(src)
    _log_audit(db, company_id, "SOURCE_ADDED", "SUCCESS", f"Added {category} source: {clean_url}")
    db.commit()
    db.refresh(src)
    return src


def ingest_internal_upload(
    db: Session,
    company: Company,
    filename: str,
    raw_bytes: bytes,
) -> Dict[str, Any]:
    """Validate, parse, analyze, and score an uploaded internal document (CSV/Excel/PDF/TXT)."""
    parsed = parse_internal_document(filename, raw_bytes)
    doc = InternalDocument(
        company_id=company.id,
        filename=parsed["filename"],
        file_type=parsed["file_type"],
        file_size_bytes=parsed["file_size_bytes"],
        extracted_summary=parsed["extracted_summary"],
        extracted_signals_count=len(parsed["items"]),
        theme_breakdown=parsed["theme_breakdown"],
    )
    db.add(doc)
    db.flush()

    internal_url = f"internal://upload/{company.id}/{doc.id}/{parsed['filename']}"
    src = IntelligenceSource(
        company_id=company.id,
        name=f"Internal Upload: {parsed['filename']}",
        url=internal_url,
        category="INTERNAL",
        source_type="internal",
        reason_for_inclusion="Uploaded internal business document (customer feedback, sales objections, product requests, lost deals).",
        credibility_score=95.0,
        relevance_score=95.0,
        update_frequency="manual",
        approval_status="APPROVED",
        monitoring_status="ACTIVE",
        health_status="HEALTHY",
        last_checked=datetime.now(timezone.utc),
        last_successful_crawl=datetime.now(timezone.utc),
    )
    db.add(src)
    db.flush()

    existing_hashes = {
        r.content_hash
        for r in db.query(IntelligenceSignal.content_hash)
        .filter(IntelligenceSignal.company_id == company.id)
        .all()
    }
    kw_list = _company_keywords(company)
    saved_count = 0

    for item in parsed["items"]:
        c_hash = compute_content_hash(item["title"], item["text"])
        is_dup, _ = check_duplicate_or_changed(c_hash, existing_hashes)
        if is_dup:
            continue
        existing_hashes.add(c_hash)

        analysis = analyze_collected_signal(
            company_name=company.name,
            industry=company.industry or "Business",
            category="INTERNAL",
            title=item["title"],
            content=item["text"],
            source_url=internal_url,
            verification_status="INTERNAL_DOCUMENT",
        )
        now_dt = datetime.now(timezone.utc)
        scores = score_intelligence_signal(
            title=item["title"],
            content=item["text"],
            company_name=company.name,
            company_keywords=kw_list,
            category="INTERNAL",
            source_credibility=95.0,
            published_at=now_dt,
            discovered_at=now_dt,
            is_changed=False,
            evidence_snippet=analysis["evidence_snippet"],
            signal_polarity=analysis["signal_polarity"],
        )

        rec = IntelligenceSignal(
            company_id=company.id,
            source_id=src.id,
            category="INTERNAL",
            title=item["title"],
            source_name=src.name,
            source_url=internal_url,
            published_at=now_dt,
            discovered_at=now_dt,
            content_hash=c_hash,
            raw_content=item["text"][:8000],
            **analysis,
            **scores,
        )
        db.add(rec)
        saved_count += 1

    _log_audit(db, company.id, "INTERNAL_UPLOAD", "SUCCESS", f"Ingested {parsed['filename']} ({saved_count} signals).")
    db.commit()
    return {
        "document_id": doc.id,
        "filename": parsed["filename"],
        "signals_saved": saved_count,
        "theme_breakdown": parsed["theme_breakdown"],
    }


def run_monitoring_crawl(
    db: Session,
    company: Company,
    max_sources: int = 20,
    categories: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Crawl approved active external sources, deduplicate, analyze, and rank genuine signals."""
    q = db.query(IntelligenceSource).filter(
        IntelligenceSource.company_id == company.id,
        IntelligenceSource.approval_status == "APPROVED",
        IntelligenceSource.monitoring_status == "ACTIVE",
        IntelligenceSource.category != "INTERNAL",
    )
    if categories:
        q = q.filter(IntelligenceSource.category.in_(categories))
    sources = q.order_by(IntelligenceSource.relevance_score.desc()).limit(max_sources).all()

    existing_hashes = {
        r.content_hash
        for r in db.query(IntelligenceSignal.content_hash)
        .filter(IntelligenceSignal.company_id == company.id)
        .all()
    }
    kw_list = _company_keywords(company)

    sources_checked = 0
    new_signals = 0
    duplicates_skipped = 0
    errors = 0

    for src in sources:
        sources_checked += 1
        prev_hist = (
            db.query(CrawlHistory)
            .filter(CrawlHistory.source_id == src.id, CrawlHistory.status == "SUCCESS")
            .order_by(CrawlHistory.crawled_at.desc())
            .first()
        )
        prev_hash = prev_hist.content_hash if prev_hist else None

        res = crawl_url(src.url, source_type=src.source_type)
        now_dt = datetime.now(timezone.utc)
        src.last_checked = now_dt

        if res["status"] != "SUCCESS":
            errors += 1
            src.health_status = "BLOCKED" if res["status"] == "BLOCKED" else ("DEAD" if res["status"] == "DEAD" else "DEGRADED")
            db.add(
                CrawlHistory(
                    source_id=src.id,
                    status=res["status"],
                    http_status=res["http_status"],
                    items_found=0,
                    items_saved=0,
                    error_message=res["error"],
                )
            )
            continue

        src.health_status = "HEALTHY"
        src.last_successful_crawl = now_dt
        saved_for_src = 0
        items_found = len(res["items"])

        for item in res["items"][:4]:
            c_hash = item["content_hash"]
            is_dup, is_changed = check_duplicate_or_changed(c_hash, existing_hashes, prev_hash)
            if is_dup:
                duplicates_skipped += 1
                continue
            existing_hashes.add(c_hash)

            analysis = analyze_collected_signal(
                company_name=company.name,
                industry=company.industry or "Business",
                category=src.category,
                title=item["title"],
                content=item["text"],
                source_url=item["url"],
                verification_status="VERIFIED_PUBLIC_SOURCE",
            )
            scores = score_intelligence_signal(
                title=item["title"],
                content=item["text"],
                company_name=company.name,
                company_keywords=kw_list,
                category=src.category,
                source_credibility=src.credibility_score,
                published_at=item.get("published_at"),
                discovered_at=now_dt,
                is_changed=is_changed,
                evidence_snippet=analysis["evidence_snippet"],
                signal_polarity=analysis["signal_polarity"],
            )

            rec = IntelligenceSignal(
                company_id=company.id,
                source_id=src.id,
                category=src.category,
                title=item["title"],
                source_name=src.name,
                source_url=item["url"],
                published_at=item.get("published_at"),
                discovered_at=now_dt,
                content_hash=c_hash,
                raw_content=item["text"][:8000],
                is_changed=is_changed,
                **analysis,
                **scores,
            )
            db.add(rec)
            saved_for_src += 1
            new_signals += 1

        db.add(
            CrawlHistory(
                source_id=src.id,
                status="SUCCESS" if saved_for_src > 0 else "NO_CHANGE",
                http_status=res["http_status"],
                items_found=items_found,
                items_saved=saved_for_src,
                content_hash=res["content_hash"],
            )
        )

    _log_audit(
        db,
        company.id,
        "MONITORING_CRAWL",
        "SUCCESS",
        f"Checked {sources_checked} sources: {new_signals} new signals, {duplicates_skipped} duplicates skipped, {errors} errors.",
    )
    db.commit()
    return {
        "company_id": company.id,
        "sources_checked": sources_checked,
        "new_signals": new_signals,
        "duplicates_skipped": duplicates_skipped,
        "errors": errors,
    }


def generate_and_save_brief(
    db: Session,
    company: Company,
    period_label: Optional[str] = None,
) -> IntelligenceBrief:
    """Build Monday Morning Executive Brief from stored database records and export PDF."""
    recs = (
        db.query(IntelligenceSignal)
        .filter(IntelligenceSignal.company_id == company.id)
        .order_by(IntelligenceSignal.discovered_at.desc())
        .all()
    )

    serialized: List[Dict[str, Any]] = [
        {
            "id": r.id,
            "title": r.title,
            "category": r.category,
            "source_name": r.source_name,
            "source_url": r.source_url,
            "published_at": r.published_at,
            "discovered_at": r.discovered_at,
            "evidence_snippet": r.evidence_snippet,
            "verification_status": r.verification_status,
            "potential_impact": r.potential_impact,
            "recommended_action": r.recommended_action,
            "signal_polarity": r.signal_polarity,
            "why_it_matters": r.why_it_matters,
            "total_score": r.total_score,
            "priority_tier": r.priority_tier,
            "score_explanation": r.score_explanation,
        }
        for r in recs
    ]

    qs = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.company_id == company.id)
        .order_by(InterviewQuestion.question_order.asc())
        .all()
    )
    highlights = [
        {"topic": q.topic, "answer_text": q.answer.answer_text}
        for q in qs
        if q.answer and not q.answer.is_skipped and q.answer.answer_text
    ]

    brief_data = generate_monday_brief(
        company_name=company.name,
        website=company.website,
        industry=company.industry or "Business",
        records=serialized,
        interview_highlights=highlights,
        period_label=period_label,
    )

    slug = re.sub(r"[^a-z0-9]+", "_", company.name.lower()).strip("_") or "company"
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_dir = PROJECT_ROOT / "reports" / "generated"
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = export_brief_to_pdf(brief_data["structured_payload"], out_dir / f"{slug}_monday_brief_{ts}.pdf")

    brief = IntelligenceBrief(
        company_id=company.id,
        title=brief_data["title"],
        period_label=brief_data["period_label"],
        executive_summary=brief_data["executive_summary"],
        html_content=brief_data["html_content"],
        email_text=brief_data["email_text"],
        pdf_path=str(pdf_path),
        structured_payload=brief_data["structured_payload"],
    )
    db.add(brief)
    db.flush()

    for act in brief_data["actions"]:
        db.add(
            RecommendedAction(
                brief_id=brief.id,
                action_title=act["action_title"],
                rationale=act["rationale"],
                owner_area=act["owner_area"],
                priority=act["priority"],
                status="OPEN",
                source_url=act["source_url"],
            )
        )

    _log_audit(db, company.id, "BRIEF_GENERATED", "SUCCESS", f"Generated Monday Brief #{brief.id} ({len(serialized)} signals).")
    db.commit()
    db.refresh(brief)
    return brief


def run_monthly_source_audit(db: Session, company: Company) -> Dict[str, Any]:
    """Audit sources for dead URLs, inactivity, duplicates, and generate SourceHealthReport."""
    sources = (
        db.query(IntelligenceSource)
        .filter(IntelligenceSource.company_id == company.id, IntelligenceSource.category != "INTERNAL")
        .all()
    )
    now_dt = datetime.now(timezone.utc)
    seen_urls: set[str] = set()
    dup_count = 0
    inactive_count = 0
    healthy = degraded = dead = blocked = 0
    recommendations: List[str] = []
    source_details: List[Dict[str, Any]] = []

    for src in sources:
        norm = src.url.rstrip("/").lower()
        if norm in seen_urls:
            dup_count += 1
            recommendations.append(f"Remove duplicate source URL: {src.url}")
        seen_urls.add(norm)

        res = check_source_health_status(src.url, src.source_type)
        src.health_status = res["health_status"]
        src.last_checked = now_dt

        if res["health_status"] == "HEALTHY":
            healthy += 1
        elif res["health_status"] == "BLOCKED":
            blocked += 1
            recommendations.append(f"Blocked ({src.name}): {res['recommendation']}")
        elif res["health_status"] == "DEAD":
            dead += 1
            src.monitoring_status = "DISABLED"
            recommendations.append(f"Dead URL deactivated ({src.name}): {src.url}")
        else:
            degraded += 1
            recommendations.append(f"Degraded ({src.name}): {res['recommendation']}")

        if src.last_successful_crawl:
            last_ok = src.last_successful_crawl
            if last_ok.tzinfo is None:
                last_ok = last_ok.replace(tzinfo=timezone.utc)
            if (now_dt - last_ok).days > 30:
                inactive_count += 1
                recommendations.append(f"Inactive >30 days ({src.name}) — reassess relevance or replace.")

        source_details.append(
            {
                "source_id": src.id,
                "name": src.name,
                "url": src.url,
                "category": src.category,
                "health_status": res["health_status"],
                "http_status": res["http_status"],
                "response_time_ms": res["response_time_ms"],
                "recommendation": res["recommendation"],
            }
        )

    if not recommendations:
        recommendations.append("All monitored sources are healthy and unique.")

    report = SourceHealthReport(
        company_id=company.id,
        total_sources_checked=len(sources),
        healthy_count=healthy,
        degraded_count=degraded,
        dead_count=dead,
        blocked_count=blocked,
        inactive_count=inactive_count,
        duplicate_urls_count=dup_count,
        recommendations=recommendations[:20],
        source_details=source_details,
    )
    db.add(report)
    _log_audit(
        db,
        company.id,
        "MONTHLY_SOURCE_AUDIT",
        "SUCCESS",
        f"Audited {len(sources)} sources: {healthy} healthy, {degraded} degraded, {dead} dead, {blocked} blocked.",
    )
    db.commit()
    db.refresh(report)
    return {
        "report_id": report.id,
        "company_id": company.id,
        "checked": len(sources),
        "healthy": healthy,
        "degraded": degraded,
        "dead": dead,
        "blocked": blocked,
        "inactive": inactive_count,
        "duplicates": dup_count,
        "recommendations": recommendations[:20],
    }
