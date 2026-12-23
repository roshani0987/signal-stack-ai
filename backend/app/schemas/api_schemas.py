"""Pydantic request and response schemas for Signal Stack AI."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class CompanyCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    website: str = Field(..., min_length=4, max_length=500)
    business_context: Optional[str] = Field(default="", max_length=2000)
    auto_research: bool = True


class CompanyContextUpdate(BaseModel):
    industry: Optional[str] = Field(default=None, max_length=150)
    business_context: Optional[str] = Field(default=None, max_length=2000)
    reassess_sources: bool = True


class ProfileUpdate(BaseModel):
    overview: Optional[str] = None
    industry: Optional[str] = None
    business_model: Optional[str] = None
    positioning: Optional[str] = None
    products_services: Optional[List[str]] = None
    target_customers: Optional[List[str]] = None
    verified_facts: Optional[List[str]] = None
    ai_interpretations: Optional[List[str]] = None
    unverified_assumptions: Optional[List[str]] = None
    strategic_priorities: Optional[List[str]] = None


class InterviewAnswerSubmit(BaseModel):
    question_id: int
    answer_text: str = ""
    is_skipped: bool = False


class SourceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    url: str = Field(..., min_length=5, max_length=1000)
    category: Literal["CUSTOMERS", "COMPETITORS", "MARKET", "INTERNAL"]
    source_type: Literal["webpage", "rss", "google_news_rss", "sitemap", "community", "internal"] = "webpage"
    reason_for_inclusion: str = Field(default="Manually added intelligence source.", max_length=1000)
    credibility_score: float = Field(default=75.0, ge=0.0, le=100.0)
    approval_status: Literal["PENDING", "APPROVED", "REJECTED"] = "APPROVED"


class SourceApprovalUpdate(BaseModel):
    approval_status: Literal["PENDING", "APPROVED", "REJECTED"]
    monitoring_status: Optional[Literal["ACTIVE", "PAUSED", "DISABLED"]] = None


class CompetitorCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    website: Optional[str] = Field(default="", max_length=500)
    competitor_type: Literal["Direct", "Indirect", "Substitute"] = "Direct"
    why_it_matters: str = Field(default="", max_length=1000)
    monitoring_focus: str = Field(default="Pricing, product launches, partnerships, positioning, expansion, reviews", max_length=500)


class CrawlRequest(BaseModel):
    max_sources: int = Field(default=25, ge=1, le=50)
    categories: Optional[List[Literal["CUSTOMERS", "COMPETITORS", "MARKET"]]] = None


class ActionStatusUpdate(BaseModel):
    status: Literal["OPEN", "IN_PROGRESS", "DONE"]


class SchedulerConfigUpdate(BaseModel):
    timezone: str = "Asia/Kolkata"
    weekly_brief_day: str = "mon"
    weekly_brief_hour: int = Field(default=7, ge=0, le=23)
    weekly_brief_minute: int = Field(default=30, ge=0, le=59)
    monthly_audit_day: int = Field(default=1, ge=1, le=28)
    monthly_audit_hour: int = Field(default=6, ge=0, le=23)


class RankingWeightsUpdate(BaseModel):
    source_reliability: float = Field(default=0.14, ge=0.0, le=1.0)
    evidence_strength: float = Field(default=0.12, ge=0.0, le=1.0)
    strategic_relevance: float = Field(default=0.22, ge=0.0, le=1.0)
    business_impact: float = Field(default=0.20, ge=0.0, le=1.0)
    urgency_score: float = Field(default=0.14, ge=0.0, le=1.0)
    recency_score: float = Field(default=0.10, ge=0.0, le=1.0)
    novelty_score: float = Field(default=0.08, ge=0.0, le=1.0)


class GeminiSettingsUpdate(BaseModel):
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = "gemini-2.0-flash"
