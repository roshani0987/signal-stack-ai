"""End-to-end live demonstration runner for MeetUniversity + 2 different-industry companies."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core.database import init_db, session_scope
from backend.app.models.entities import IntelligenceSignal, IntelligenceSource
from backend.app.services.intelligence_service import (
    create_or_get_company,
    generate_and_save_brief,
    ingest_internal_upload,
    run_monitoring_crawl,
    run_monthly_source_audit,
    submit_interview_answer,
    update_company_context_and_reassess,
)

DEMO_COMPANIES = [
    {
        "name": "MeetUniversity",
        "website": "https://www.meetuniversity.com",
        "context": "International higher education discovery and university admissions marketplace",
        "interview_answers": [
            "Revenue comes from partner university student placement commissions and institutional recruitment campaigns.",
            "Highest-value segment is postgraduate STEM applicants targeting UK, Canada, USA, and Australia.",
            "Students struggle with fragmented university shortlisting, scholarship clarity, and visa timeline uncertainty.",
            "Trusted university partnerships and transparent end-to-end counseling workflow.",
            "Shiksha Study Abroad, Yocket, Leverage Edu, and IDP Education.",
        ],
        "internal_csv": (
            "date,source_type,topic,note\n"
            "2026-12-08,Counseling Log,Sales Objection,Applicants ask for faster transparent turnaround on UK CAS and visa document checklists\n"
            "2026-12-10,Partner Feedback,Product Request,Partner universities requested automated pre-screening for IELTS and GPA eligibility\n"
            "2026-12-11,Lost Deal,Lost-Deal Reason,Lost deal when student went with competing counselor offering instant scholarship estimator\n"
        ),
    },
    {
        "name": "Razorpay",
        "website": "https://razorpay.com",
        "context": "Online payment gateway, UPI checkout, and B2B fintech banking suite for Indian merchants",
        "interview_answers": [
            "Primary revenue is transaction processing MDR fees and RazorpayX B2B banking subscriptions.",
            "High-GMV D2C brands and SaaS platforms provide the highest net revenue retention.",
            "Merchants face checkout drop-offs, settlement reconciliation friction, and RBI compliance complexity.",
        ],
        "internal_csv": (
            "date,source_type,topic,note\n"
            "2026-12-09,Sales Lost Deal,Pricing Objection,Mid-market D2C merchant compared international card MDR rates against rival gateway\n"
            "2026-12-11,Support Ticket,Product Request,Merchants requested automated GST invoice reconciliation inside payout dashboard\n"
        ),
    },
    {
        "name": "Practo",
        "website": "https://www.practo.com",
        "context": "Digital healthcare platform connecting patients with doctors, clinics, teleconsultations, and diagnostics",
        "interview_answers": [
            "Revenue stems from clinic SaaS subscriptions, online doctor consultation fees, and diagnostic booking commissions.",
            "Multi-specialty clinics and repeat urban teleconsultation patients drive highest lifetime value.",
            "Patients struggle with appointment wait times, doctor availability transparency, and fragmented lab reports.",
        ],
        "internal_csv": (
            "date,source_type,topic,note\n"
            "2026-12-07,Clinic Onboarding,Objection,Independent clinics cited staff training effort as barrier to switching practice management software\n"
            "2026-12-12,Patient Feedback,Feature Request,Patients requested WhatsApp reminders for follow-up lab report reviews\n"
        ),
    },
]


def main() -> None:
    init_db()
    summary = []

    with session_scope() as db:
        for cfg in DEMO_COMPANIES:
            print(f"\n=== Running Live Pipeline: {cfg['name']} ({cfg['website']}) ===")
            comp = create_or_get_company(
                db,
                name=cfg["name"],
                website=cfg["website"],
                business_context=cfg["context"],
                auto_research=True,
            )

            qs = sorted(comp.questions, key=lambda q: q.question_order)
            for idx, ans_text in enumerate(cfg["interview_answers"]):
                if idx < len(qs):
                    submit_interview_answer(db, qs[idx].id, ans_text, is_skipped=False)
            if len(qs) > len(cfg["interview_answers"]):
                submit_interview_answer(db, qs[len(cfg["interview_answers"])].id, "", is_skipped=True)

            # Approve discovered sources across CUSTOMERS, COMPETITORS, MARKET (MeetUniversity targets >=20 approved)
            target_per_cat = 8 if cfg["name"] == "MeetUniversity" else 4
            for cat in ("CUSTOMERS", "COMPETITORS", "MARKET"):
                cat_sources = (
                    db.query(IntelligenceSource)
                    .filter(IntelligenceSource.company_id == comp.id, IntelligenceSource.category == cat)
                    .order_by(IntelligenceSource.relevance_score.desc())
                    .limit(target_per_cat)
                    .all()
                )
                for s in cat_sources:
                    s.approval_status = "APPROVED"
                    s.monitoring_status = "ACTIVE"
            db.commit()

            upload_res = ingest_internal_upload(
                db, comp, f"{cfg['name'].lower()}_internal_notes.csv", cfg["internal_csv"].encode("utf-8")
            )

            crawl_res = run_monitoring_crawl(db, comp, max_sources=24 if cfg["name"] == "MeetUniversity" else 12)
            brief = generate_and_save_brief(db, comp, period_label="Week of 2026-12-15")
            audit_res = run_monthly_source_audit(db, comp)

            db.refresh(comp)
            approved_count = sum(1 for s in comp.sources if s.approval_status == "APPROVED")
            total_signals = db.query(IntelligenceSignal).filter(IntelligenceSignal.company_id == comp.id).count()

            # Test context change & reassessment on MeetUniversity
            reassess_info = None
            if cfg["name"] == "MeetUniversity":
                reassess_info = update_company_context_and_reassess(
                    db,
                    comp,
                    industry=comp.industry,
                    business_context="International STEM & UK/Canada study abroad admissions marketplace with partner scholarship matching",
                    reassess_sources=True,
                )

            item = {
                "company_id": comp.id,
                "company": comp.name,
                "industry": comp.industry,
                "competitors_count": len(comp.competitors),
                "competitors": [c.name for c in comp.competitors],
                "questions_count": len(comp.questions),
                "sources_total": len(comp.sources),
                "sources_approved": approved_count,
                "internal_signals": upload_res["signals_saved"],
                "crawl": crawl_res,
                "total_signals": total_signals,
                "brief_id": brief.id,
                "brief_pdf": brief.pdf_path,
                "audit_healthy": audit_res["healthy"],
                "audit_total": audit_res["checked"],
                "context_reassessment": reassess_info,
            }
            summary.append(item)
            print(json.dumps(item, indent=2))

    out_path = PROJECT_ROOT / "documentation" / "demo_run_output.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    total_all = sum(s["total_signals"] for s in summary)
    print(f"\nDemo run completed. Total signals across all companies: {total_all}. Summary written to {out_path}")


if __name__ == "__main__":
    main()
