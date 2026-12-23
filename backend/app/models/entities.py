"""SQLAlchemy ORM models for all Signal Stack AI entities."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    website: Mapped[str] = mapped_column(String(500), nullable=False)
    industry: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    business_context: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    profile: Mapped[Optional["CompanyProfile"]] = relationship(
        back_populates="company", uselist=False, cascade="all, delete-orphan"
    )
    questions: Mapped[List["InterviewQuestion"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    sources: Mapped[List["IntelligenceSource"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    competitors: Mapped[List["Competitor"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    signals: Mapped[List["IntelligenceSignal"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    briefs: Mapped[List["IntelligenceBrief"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    documents: Mapped[List["InternalDocument"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    health_reports: Mapped[List["SourceHealthReport"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )


class CompanyProfile(Base):
    __tablename__ = "company_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"), unique=True)
    overview: Mapped[str] = mapped_column(Text, default="")
    industry: Mapped[str] = mapped_column(String(150), default="Unknown")
    business_model: Mapped[str] = mapped_column(Text, default="")
    positioning: Mapped[str] = mapped_column(Text, default="")
    products_services: Mapped[list] = mapped_column(JSON, default=list)
    target_customers: Mapped[list] = mapped_column(JSON, default=list)
    # Epistemic separation: Verified Facts vs AI Interpretations vs Unverified Assumptions
    verified_facts: Mapped[list] = mapped_column(JSON, default=list)
    ai_interpretations: Mapped[list] = mapped_column(JSON, default=list)
    unverified_assumptions: Mapped[list] = mapped_column(JSON, default=list)
    strategic_priorities: Mapped[list] = mapped_column(JSON, default=list)
    raw_research_meta: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    company: Mapped["Company"] = relationship(back_populates="profile")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"
    __table_args__ = (
        UniqueConstraint("company_id", "question_order", name="uq_company_question_order"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    question_order: Mapped[int] = mapped_column(Integer, nullable=False)
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, default="")
    is_followup: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    company: Mapped["Company"] = relationship(back_populates="questions")
    answer: Mapped[Optional["InterviewAnswer"]] = relationship(
        back_populates="question", uselist=False, cascade="all, delete-orphan"
    )


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("interview_questions.id", ondelete="CASCADE"), unique=True)
    answer_text: Mapped[str] = mapped_column(Text, default="")
    is_skipped: Mapped[bool] = mapped_column(Boolean, default=False)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    question: Mapped["InterviewQuestion"] = relationship(back_populates="answer")


class IntelligenceSource(Base):
    __tablename__ = "intelligence_sources"
    __table_args__ = (
        UniqueConstraint("company_id", "url", name="uq_company_source_url"),
        CheckConstraint(
            "category IN ('CUSTOMERS', 'COMPETITORS', 'MARKET', 'INTERNAL')",
            name="chk_source_category",
        ),
        CheckConstraint(
            "approval_status IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="chk_source_approval",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), default="webpage")  # webpage | rss | google_news_rss | sitemap | community | internal
    reason_for_inclusion: Mapped[str] = mapped_column(Text, default="")
    credibility_score: Mapped[float] = mapped_column(Float, default=70.0)
    relevance_score: Mapped[float] = mapped_column(Float, default=75.0)
    update_frequency: Mapped[str] = mapped_column(String(50), default="weekly")
    approval_status: Mapped[str] = mapped_column(String(20), default="PENDING")
    monitoring_status: Mapped[str] = mapped_column(String(20), default="ACTIVE")  # ACTIVE | PAUSED | DISABLED
    health_status: Mapped[str] = mapped_column(String(30), default="UNKNOWN")  # HEALTHY | DEGRADED | DEAD | BLOCKED | UNKNOWN
    last_checked: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_successful_crawl: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    company: Mapped["Company"] = relationship(back_populates="sources")
    signals: Mapped[List["IntelligenceSignal"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    crawl_history: Mapped[List["CrawlHistory"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class Competitor(Base):
    __tablename__ = "competitors"
    __table_args__ = (
        UniqueConstraint("company_id", "name", name="uq_company_competitor"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    competitor_type: Mapped[str] = mapped_column(String(50), default="Direct")  # Direct | Indirect | Substitute
    why_it_matters: Mapped[str] = mapped_column(Text, default="")
    monitoring_focus: Mapped[str] = mapped_column(Text, default="Pricing, product launches, partnerships, positioning, expansion, reviews")
    pricing_notes: Mapped[str] = mapped_column(Text, default="")
    positioning_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    company: Mapped["Company"] = relationship(back_populates="competitors")


class IntelligenceSignal(Base):
    __tablename__ = "intelligence_signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("intelligence_sources.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(30), nullable=False)  # CUSTOMERS | COMPETITORS | MARKET | INTERNAL
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    raw_content: Mapped[str] = mapped_column(Text, default="")

    # Intelligence Analysis fields (Section 8)
    what_happened: Mapped[str] = mapped_column(Text, default="")
    evidence_snippet: Mapped[str] = mapped_column(Text, default="")
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    verification_status: Mapped[str] = mapped_column(String(50), default="VERIFIED_PUBLIC_SOURCE")
    why_it_matters: Mapped[str] = mapped_column(Text, default="")
    business_area: Mapped[str] = mapped_column(String(100), default="Strategy")
    signal_polarity: Mapped[str] = mapped_column(String(30), default="NEUTRAL")  # OPPORTUNITY | THREAT | NEUTRAL
    urgency_level: Mapped[str] = mapped_column(String(20), default="MEDIUM")  # HIGH | MEDIUM | LOW
    potential_impact: Mapped[str] = mapped_column(Text, default="")
    recommended_action: Mapped[str] = mapped_column(Text, default="")
    internal_theme: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    sentiment_label: Mapped[str] = mapped_column(String(20), default="Neutral")
    sentiment_score: Mapped[float] = mapped_column(Float, default=0.0)
    is_changed: Mapped[bool] = mapped_column(Boolean, default=False)

    # 7 Separate Explainable Ranking Scores (0-100)
    source_reliability: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_strength: Mapped[float] = mapped_column(Float, default=0.0)
    strategic_relevance: Mapped[float] = mapped_column(Float, default=0.0)
    business_impact: Mapped[float] = mapped_column(Float, default=0.0)
    urgency_score: Mapped[float] = mapped_column(Float, default=0.0)
    recency_score: Mapped[float] = mapped_column(Float, default=0.0)
    novelty_score: Mapped[float] = mapped_column(Float, default=0.0)
    total_score: Mapped[float] = mapped_column(Float, default=0.0)
    priority_tier: Mapped[str] = mapped_column(String(20), default="MEDIUM")  # HIGH | MEDIUM | LOW
    score_explanation: Mapped[str] = mapped_column(Text, default="")

    company: Mapped["Company"] = relationship(back_populates="signals")
    source: Mapped[Optional["IntelligenceSource"]] = relationship(back_populates="signals")


class InternalDocument(Base):
    __tablename__ = "internal_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    extracted_summary: Mapped[str] = mapped_column(Text, default="")
    extracted_signals_count: Mapped[int] = mapped_column(Integer, default=0)
    theme_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    company: Mapped["Company"] = relationship(back_populates="documents")


class IntelligenceBrief(Base):
    __tablename__ = "intelligence_briefs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    period_label: Mapped[str] = mapped_column(String(100), nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, default="")
    html_content: Mapped[str] = mapped_column(Text, default="")
    email_text: Mapped[str] = mapped_column(Text, default="")
    pdf_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    structured_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    is_saved: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    company: Mapped["Company"] = relationship(back_populates="briefs")
    actions: Mapped[List["RecommendedAction"]] = relationship(
        back_populates="brief", cascade="all, delete-orphan"
    )


class RecommendedAction(Base):
    __tablename__ = "recommended_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    brief_id: Mapped[int] = mapped_column(ForeignKey("intelligence_briefs.id", ondelete="CASCADE"))
    action_title: Mapped[str] = mapped_column(String(300), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, default="")
    owner_area: Mapped[str] = mapped_column(String(100), default="Leadership")
    priority: Mapped[str] = mapped_column(String(20), default="HIGH")
    status: Mapped[str] = mapped_column(String(30), default="OPEN")  # OPEN | IN_PROGRESS | DONE
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    brief: Mapped["IntelligenceBrief"] = relationship(back_populates="actions")


class ScheduledJob(Base):
    __tablename__ = "scheduled_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    job_name: Mapped[str] = mapped_column(String(200), nullable=False)
    schedule_expr: Mapped[str] = mapped_column(String(120), nullable=False)
    timezone: Mapped[str] = mapped_column(String(60), default="Asia/Kolkata")
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_status: Mapped[str] = mapped_column(String(30), default="SCHEDULED")
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class SourceHealthReport(Base):
    __tablename__ = "source_health_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    total_sources_checked: Mapped[int] = mapped_column(Integer, default=0)
    healthy_count: Mapped[int] = mapped_column(Integer, default=0)
    degraded_count: Mapped[int] = mapped_column(Integer, default=0)
    dead_count: Mapped[int] = mapped_column(Integer, default=0)
    blocked_count: Mapped[int] = mapped_column(Integer, default=0)
    inactive_count: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_urls_count: Mapped[int] = mapped_column(Integer, default=0)
    recommendations: Mapped[list] = mapped_column(JSON, default=list)
    source_details: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    company: Mapped["Company"] = relationship(back_populates="health_reports")


class CrawlHistory(Base):
    __tablename__ = "crawl_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("intelligence_sources.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # SUCCESS | NO_CHANGE | ERROR | BLOCKED | DEAD
    http_status: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    items_found: Mapped[int] = mapped_column(Integer, default=0)
    items_saved: Mapped[int] = mapped_column(Integer, default=0)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    crawled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    source: Mapped["IntelligenceSource"] = relationship(back_populates="crawl_history")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[Optional[int]] = mapped_column(ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="SUCCESS")
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
