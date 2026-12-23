"""Weekly automated crawl, deduplication, signal ranking, and Monday Brief generation."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

from backend.app.core.database import session_scope
from backend.app.models.entities import Company, ScheduledJob
from backend.app.services.intelligence_service import generate_and_save_brief, run_monitoring_crawl

logger = logging.getLogger("signal_stack.weekly_monitor")


def execute_weekly_monitoring(company_id: int | None = None) -> Dict[str, Any]:
    """Run weekly crawl + brief generation across all active companies (or one specified)."""
    results: List[Dict[str, Any]] = []
    status = "SUCCESS"
    last_err = None

    try:
        with session_scope() as db:
            q = db.query(Company).filter(Company.is_active.is_(True))
            if company_id is not None:
                q = q.filter(Company.id == company_id)
            companies = q.all()

            for comp in companies:
                crawl_res = run_monitoring_crawl(db, comp, max_sources=20)
                brief = generate_and_save_brief(db, comp)
                results.append(
                    {
                        "company_id": comp.id,
                        "company_name": comp.name,
                        "crawl": crawl_res,
                        "brief_id": brief.id,
                    }
                )

            job_row = db.query(ScheduledJob).filter(ScheduledJob.job_key == "weekly_brief_job").first()
            if job_row:
                job_row.last_run_at = datetime.now(timezone.utc)
                job_row.last_status = "SUCCESS"
                job_row.last_error = None
    except Exception as exc:
        status = "ERROR"
        last_err = str(exc)
        logger.exception("Weekly monitoring failed: %s", exc)
        with session_scope() as db:
            job_row = db.query(ScheduledJob).filter(ScheduledJob.job_key == "weekly_brief_job").first()
            if job_row:
                job_row.last_run_at = datetime.now(timezone.utc)
                job_row.last_status = "ERROR"
                job_row.last_error = last_err

    return {"status": status, "companies_processed": len(results), "details": results, "error": last_err}
