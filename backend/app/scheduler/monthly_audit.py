"""Monthly automated source health audit, dead-URL check, and duplicate detection."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

from backend.app.core.database import session_scope
from backend.app.models.entities import Company, ScheduledJob
from backend.app.services.intelligence_service import run_monthly_source_audit

logger = logging.getLogger("signal_stack.monthly_audit")


def execute_monthly_audit(company_id: int | None = None) -> Dict[str, Any]:
    """Run monthly source health audit across all active companies (or one specified)."""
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
                audit_res = run_monthly_source_audit(db, comp)
                results.append({"company_name": comp.name, **audit_res})

            job_row = db.query(ScheduledJob).filter(ScheduledJob.job_key == "monthly_audit_job").first()
            if job_row:
                job_row.last_run_at = datetime.now(timezone.utc)
                job_row.last_status = "SUCCESS"
                job_row.last_error = None
    except Exception as exc:
        status = "ERROR"
        last_err = str(exc)
        logger.exception("Monthly audit failed: %s", exc)
        with session_scope() as db:
            job_row = db.query(ScheduledJob).filter(ScheduledJob.job_key == "monthly_audit_job").first()
            if job_row:
                job_row.last_run_at = datetime.now(timezone.utc)
                job_row.last_status = "ERROR"
                job_row.last_error = last_err

    return {"status": status, "companies_audited": len(results), "details": results, "error": last_err}
