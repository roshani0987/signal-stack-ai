"""APScheduler singleton manager preventing duplicate jobs across restarts."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from backend.app.core.config import get_settings
from backend.app.core.database import init_db, session_scope
from backend.app.models.entities import ScheduledJob
from backend.app.scheduler.monthly_audit import execute_monthly_audit
from backend.app.scheduler.weekly_monitor import execute_weekly_monitoring

logger = logging.getLogger("signal_stack.scheduler")


class SchedulerManager:
    """Manages APScheduler lifecycle with deterministic job IDs (zero duplicates)."""

    def __init__(self) -> None:
        self._scheduler: BackgroundScheduler | None = None

    def start(
        self,
        timezone_str: str | None = None,
        weekly_day: str | None = None,
        weekly_hour: int | None = None,
        weekly_minute: int | None = None,
        monthly_day: int | None = None,
        monthly_hour: int | None = None,
    ) -> None:
        settings = get_settings()
        if not settings.scheduler_enabled:
            return
        init_db()

        tz = timezone_str or settings.scheduler_timezone
        w_day = weekly_day or settings.weekly_brief_day
        w_hr = settings.weekly_brief_hour if weekly_hour is None else weekly_hour
        w_min = settings.weekly_brief_minute if weekly_minute is None else weekly_minute
        m_day = settings.monthly_audit_day if monthly_day is None else monthly_day
        m_hr = settings.monthly_audit_hour if monthly_hour is None else monthly_hour

        if self._scheduler is None:
            self._scheduler = BackgroundScheduler(timezone=tz)
            self._scheduler.start(paused=False)

        self._scheduler.add_job(
            execute_weekly_monitoring,
            trigger=CronTrigger(day_of_week=w_day, hour=w_hr, minute=w_min, timezone=tz),
            id="weekly_brief_job",
            name="Weekly Intelligence Brief & Monitoring",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        self._scheduler.add_job(
            execute_monthly_audit,
            trigger=CronTrigger(day=m_day, hour=m_hr, minute=0, timezone=tz),
            id="monthly_audit_job",
            name="Monthly Signal Stack Health Audit",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

        self._sync_job_metadata(tz, f"{w_day} {w_hr:02d}:{w_min:02d}", f"day {m_day} at {m_hr:02d}:00")

    def _sync_job_metadata(self, tz: str, weekly_expr: str, monthly_expr: str) -> None:
        if self._scheduler is None:
            return
        with session_scope() as db:
            for job_key, job_name, expr in [
                ("weekly_brief_job", "Weekly Intelligence Brief & Monitoring", weekly_expr),
                ("monthly_audit_job", "Monthly Signal Stack Health Audit", monthly_expr),
            ]:
                ap_job = self._scheduler.get_job(job_key)
                row = db.query(ScheduledJob).filter(ScheduledJob.job_key == job_key).first()
                if row is None:
                    row = ScheduledJob(job_key=job_key, job_name=job_name, schedule_expr=expr, timezone=tz)
                    db.add(row)
                row.schedule_expr = expr
                row.timezone = tz
                row.next_run_at = ap_job.next_run_time if ap_job else None
                row.is_enabled = True

    def get_jobs_snapshot(self) -> List[Dict[str, Any]]:
        with session_scope() as db:
            rows = db.query(ScheduledJob).order_by(ScheduledJob.id.asc()).all()
            return [
                {
                    "job_key": r.job_key,
                    "job_name": r.job_name,
                    "schedule_expr": r.schedule_expr,
                    "timezone": r.timezone,
                    "is_enabled": r.is_enabled,
                    "last_run_at": r.last_run_at.isoformat() if r.last_run_at else None,
                    "next_run_at": r.next_run_at.isoformat() if r.next_run_at else None,
                    "last_status": r.last_status,
                    "last_error": r.last_error,
                }
                for r in rows
            ]

    def shutdown(self) -> None:
        if self._scheduler is not None and self._scheduler.running:
            self._scheduler.shutdown(wait=False)
            self._scheduler = None


scheduler_manager = SchedulerManager()
