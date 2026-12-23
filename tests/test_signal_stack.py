"""Comprehensive pytest suite for Signal Stack AI backend."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.api.routes import set_source_approval
from backend.app.core.database import Base
from backend.app.main import app
from backend.app.scheduler.scheduler_manager import SchedulerManager
from backend.app.schemas.api_schemas import SourceApprovalUpdate
from backend.app.services.brief_engine import generate_monday_brief
from backend.app.services.company_research import _extract_competitors_from_search
from backend.app.services.interview_engine import generate_initial_interview_questions
from backend.app.services.intelligence_service import (
    add_custom_source,
    create_or_get_company,
    generate_and_save_brief,
    ingest_internal_upload,
    run_monitoring_crawl,
    submit_interview_answer,
    update_company_context_and_reassess,
)
from backend.app.services.ranking_engine import score_intelligence_signal
from backend.app.utils.crawler import crawl_url
from backend.app.utils.deduplication import check_duplicate_or_changed, compute_content_hash
from backend.app.utils.source_validator import validate_public_url


@pytest.fixture()
def db_session(tmp_path: Path):
    db_file = tmp_path / "test_signal_stack.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def test_url_validation_ssrf_protection():
    ok_pub, norm, err = validate_public_url("meetuniversity.com", resolve_dns=False)
    assert ok_pub is True
    assert norm == "https://meetuniversity.com"
    assert err == ""

    for bad_url in [
        "http://localhost:8000/admin",
        "http://127.0.0.1/secret",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "http://192.168.1.1/",
        "ftp://example.com/file",
        "",
    ]:
        ok, _, reason = validate_public_url(bad_url, resolve_dns=False)
        assert ok is False, f"Expected SSRF block for {bad_url}"
        assert reason


def test_competitor_extraction_filters_noise_words():
    hits = [
        {"title": "Compare - Definition & Antonyms - Merriam-Webster", "url": "https://www.merriam-webster.com/dictionary/compare", "snippet": "Synonyms & Antonyms of Compare in December"},
        {"title": "Yocket vs Leverage Edu for Study Abroad", "url": "https://yocket.com/compare", "snippet": "Compare Yocket with Leverage Edu and Shiksha"},
        {"title": "IDP Education Study Abroad", "url": "https://www.idp.com/india/", "snippet": "Global university admissions counseling"},
    ]
    comps = _extract_competitors_from_search("MeetUniversity", "meetuniversity.com", hits, "EdTech & Higher Education")
    names = {c["name"].lower() for c in comps}
    assert "antonyms" not in names
    assert "december" not in names
    assert "merriam" not in names
    assert "yocket" in names
    assert "idp" in names


def test_company_creation_and_interview_and_source_discovery(db_session):
    fake_research = {
        "overview": "MeetUniversity connects international applicants with global universities.",
        "industry": "EdTech & Higher Education",
        "business_model": "University placement commissions and student counseling.",
        "positioning": "Global study-abroad marketplace.",
        "products_services": ["University Search", "Admissions Counseling", "Scholarship Guidance"],
        "target_customers": ["International students", "Partner universities"],
        "verified_facts": ["Public website title retrieved from https://www.meetuniversity.com."],
        "ai_interpretations": ["Commission-led partner model."],
        "unverified_assumptions": ["Exact conversion rate by destination."],
        "strategic_priorities": ["Increase qualified student applications"],
        "competitors": [
            {"name": "Shiksha Study Abroad", "website": "https://studyabroad.shiksha.com", "competitor_type": "Direct", "why_it_matters": "Overlaps in Indian student discovery."},
            {"name": "IDP Education", "website": "https://www.idp.com", "competitor_type": "Direct", "why_it_matters": "Large global counseling network."},
        ],
        "discovered_rss_links": [],
        "discovered_internal_links": [],
        "research_meta": {"provider_mode": "Rule-Based Fallback", "crawled_pages_count": 1, "search_hits_count": 4, "site_crawl_status": "SUCCESS"},
    }
    fake_sources = [
        {
            "name": "MeetUniversity Official Website",
            "url": "https://www.meetuniversity.com",
            "category": "MARKET",
            "source_type": "webpage",
            "reason_for_inclusion": "Primary site",
            "credibility_score": 92.0,
            "relevance_score": 92.0,
            "update_frequency": "weekly",
        },
        {
            "name": "Reddit r/studyabroad Discussions",
            "url": "https://www.reddit.com/r/studyabroad/",
            "category": "CUSTOMERS",
            "source_type": "community",
            "reason_for_inclusion": "Student questions and pain points",
            "credibility_score": 68.0,
            "relevance_score": 84.0,
            "update_frequency": "weekly",
        },
    ]

    with patch("backend.app.services.intelligence_service.research_company", return_value=fake_research), \
         patch("backend.app.services.intelligence_service.discover_sources_for_company", return_value=fake_sources):
        comp = create_or_get_company(db_session, "MeetUniversity", "https://www.meetuniversity.com", "Study abroad platform")

    assert comp.id is not None
    assert comp.industry == "EdTech & Higher Education"
    assert len(comp.questions) == 10
    assert len(comp.sources) == 2

    q1 = comp.questions[0]
    res = submit_interview_answer(
        db_session,
        q1.id,
        "Primary revenue comes from partner university enrollment commissions across UK, US, and Canada.",
        is_skipped=False,
    )
    assert res["saved"] is True
    assert res["followup_created"] is not None
    db_session.refresh(comp)
    assert any("Leadership Interview" in f for f in comp.profile.verified_facts)

    # Editing an existing answer should succeed without creating duplicate followups
    edit_res = submit_interview_answer(
        db_session,
        q1.id,
        "Updated: Revenue is 70% UK university placement commissions and 30% institutional marketing.",
        is_skipped=False,
    )
    assert edit_res["edited"] is True
    assert edit_res["followup_created"] is None

    # Skip confidential question
    q2 = comp.questions[1]
    res_skip = submit_interview_answer(db_session, q2.id, "", is_skipped=True)
    assert res_skip["saved"] is True

    # Context reassessment dynamically adjusts source relevance
    reassess = update_company_context_and_reassess(db_session, comp, industry="EdTech & Higher Education", business_context="Reddit student community focus")
    assert reassess["reassessed_sources"] == 2


def test_interview_questions_adapt_across_industries():
    q_edtech = generate_initial_interview_questions(
        "MeetUniversity", "EdTech & Higher Education", "Marketplace", ["University Matching"], ["Students"], ["IDP"]
    )
    q_fintech = generate_initial_interview_questions(
        "Razorpay", "FinTech & Financial Services", "Payment Gateway", ["UPI Checkout"], ["Online Merchants"], ["Cashfree"]
    )
    assert len(q_edtech) == 10
    assert len(q_fintech) == 10
    assert q_edtech[0]["question_text"] != q_fintech[0]["question_text"]
    assert "MeetUniversity" in q_edtech[0]["question_text"]
    assert "Razorpay" in q_fintech[0]["question_text"]


def test_source_approval_crawling_dedup_and_brief_pdf(db_session):
    comp = create_or_get_company(db_session, "DemoCo", "https://example.com", "SaaS analytics", auto_research=False)
    src = add_custom_source(
        db_session,
        company_id=comp.id,
        name="Example Tech Blog",
        url="https://example.com/news",
        category="COMPETITORS",
        source_type="webpage",
        approval_status="PENDING",
    )
    assert src.approval_status == "PENDING"

    approval_res = set_source_approval(src.id, SourceApprovalUpdate(approval_status="APPROVED"), db=db_session)
    assert approval_res["approval_status"] == "APPROVED"

    mock_crawl = {
        "status": "SUCCESS",
        "http_status": 200,
        "response_time_ms": 120.5,
        "items": [
            {
                "title": "Competitor launches aggressive new pricing tier for startups",
                "url": "https://example.com/news/pricing-launch",
                "text": "Competitor launched a 30% discounted SaaS analytics tier targeting early-stage teams today, causing pricing pressure.",
                "published_at": datetime.now(timezone.utc),
                "content_hash": compute_content_hash(
                    "Competitor launches aggressive new pricing tier for startups",
                    "Competitor launched a 30% discounted SaaS analytics tier targeting early-stage teams today, causing pricing pressure.",
                ),
            }
        ],
        "content_hash": "abc123",
        "error": None,
        "metadata": {},
    }

    with patch("backend.app.services.intelligence_service.crawl_url", return_value=mock_crawl):
        first_run = run_monitoring_crawl(db_session, comp)
        assert first_run["new_signals"] == 1
        assert first_run["duplicates_skipped"] == 0

        second_run = run_monitoring_crawl(db_session, comp)
        assert second_run["new_signals"] == 0
        assert second_run["duplicates_skipped"] == 1

    # Upload internal CSV with multiple internal themes
    csv_bytes = (
        b"date,source_type,note\n"
        b"2026-12-10,Lost Deal,Lost deal to competitor due to pricing objection\n"
        b"2026-12-11,Support Ticket,Customers requested automated Slack integration\n"
    )
    up_res = ingest_internal_upload(db_session, comp, "lost_deals.csv", csv_bytes)
    assert up_res["signals_saved"] == 2
    assert up_res["theme_breakdown"]["Lost-Deal Reason"] >= 1
    assert up_res["theme_breakdown"]["Product Request"] >= 1

    brief = generate_and_save_brief(db_session, comp, period_label="Week of 2026-12-14")
    assert brief.id is not None
    assert brief.pdf_path and Path(brief.pdf_path).exists()
    assert "No meaningful customer developments" in brief.html_content


def test_crawler_handles_http_errors_gracefully():
    class FakeResp:
        def __init__(self, status_code, text="", url="https://example.com"):
            self.status_code = status_code
            self.text = text
            self.url = url

    with patch("backend.app.utils.crawler.is_robots_allowed", return_value=True), \
         patch("backend.app.utils.crawler.validate_public_url", return_value=(True, "https://example.com", "")), \
         patch("backend.app.utils.crawler.requests.get", return_value=FakeResp(404)):
        res = crawl_url("https://example.com")
        assert res["status"] == "DEAD"
        assert res["http_status"] == 404
        assert res["items"] == []


def test_deduplication_and_7_dimension_signal_scoring():
    h1 = compute_content_hash("Title A", "Some   body  text")
    h2 = compute_content_hash("title a", "some body text")
    assert h1 == h2

    is_dup, is_chg = check_duplicate_or_changed(h1, {h1}, previous_source_hash=h1)
    assert is_dup is True and is_chg is False

    h3 = compute_content_hash("Title A", "Updated pricing launch announcement")
    is_dup2, is_chg2 = check_duplicate_or_changed(h3, {h1}, previous_source_hash=h1)
    assert is_dup2 is False and is_chg2 is True

    scored = score_intelligence_signal(
        title="Urgent regulatory fee update for MeetUniversity applicants",
        content="Government announced immediate visa fee policy change affecting student admissions and revenue.",
        company_name="MeetUniversity",
        company_keywords=["MeetUniversity", "student", "admissions"],
        category="MARKET",
        source_credibility=88.0,
        published_at=datetime.now(timezone.utc),
        discovered_at=datetime.now(timezone.utc),
        is_changed=True,
        evidence_snippet="Government announced immediate visa fee policy change.",
        signal_polarity="THREAT",
    )
    assert scored["total_score"] >= 70.0
    assert scored["priority_tier"] == "HIGH"
    assert scored["source_reliability"] == 88.0
    assert scored["evidence_strength"] > 0
    assert scored["strategic_relevance"] > 0
    assert "Score" in scored["score_explanation"]


def test_brief_never_invents_opportunities_when_empty():
    brief = generate_monday_brief(
        company_name="EmptyCo",
        website="https://emptyco.example.com",
        industry="B2B SaaS",
        records=[],
        period_label="Week of 2026-12-15",
    )
    sec = brief["structured_payload"]["sections"]
    assert sec["6_opportunities"]["items"] == []
    assert "No meaningful opportunity developments" in sec["6_opportunities"]["note"]
    assert "No meaningful intelligence developments" in sec["1_executive_summary"]


def test_scheduler_no_duplicate_jobs_on_restart():
    mgr = SchedulerManager()
    mgr.start(timezone_str="Asia/Kolkata")
    mgr.start(timezone_str="Asia/Kolkata")
    jobs = mgr._scheduler.get_jobs() if mgr._scheduler else []
    assert len(jobs) == 2
    assert {j.id for j in jobs} == {"weekly_brief_job", "monthly_audit_job"}
    mgr.shutdown()


def test_fastapi_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
