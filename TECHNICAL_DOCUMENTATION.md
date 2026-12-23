# TECHNICAL DOCUMENTATION — Signal Stack AI

## 1. System Architecture

Signal Stack AI follows a decoupled client-server architecture:

- **Presentation Layer (`frontend/`)**: React 18 + Vite + Tailwind CSS SPA with React Router v6, Recharts visualizations, and Lucide icons. Communicates with the FastAPI backend via `/api/*` REST endpoints (`frontend/src/services/api.js`).
- **API & Orchestration Layer (`backend/app/api/routes.py`, `backend/app/services/intelligence_service.py`)**: FastAPI routers validate requests via Pydantic schemas (`backend/app/schemas/api_schemas.py`) and coordinate research, crawling, analysis, ranking, uploads, briefs, and audits.
- **Persistence Layer (`backend/app/models/entities.py`, `backend/app/core/database.py`)**: SQLAlchemy 2.0 ORM backed by SQLite (`data/signal_stack.db`) with foreign-key cascading enabled (`PRAGMA foreign_keys=ON`).
- **Automation Layer (`backend/app/scheduler/`)**: APScheduler `BackgroundScheduler` running two deterministic singleton jobs (`weekly_brief_job` and `monthly_audit_job`).

---

## 2. Database Schema (12 Core Models + Supporting Tables)

| Model | Purpose | Key Fields |
| :--- | :--- | :--- |
| `Company` | Tenant company entity | `id`, `name`, `website`, `industry`, `business_context`, `is_active` |
| `CompanyProfile` | Epistemically separated profile | `overview`, `business_model`, `positioning`, `products_services`, `target_customers`, `verified_facts`, `ai_interpretations`, `unverified_assumptions`, `strategic_priorities` |
| `InterviewQuestion` | 10 initial + adaptive follow-ups | `company_id`, `question_order`, `topic`, `question_text`, `rationale`, `is_followup` |
| `InterviewAnswer` | Saved & editable responses | `question_id`, `answer_text`, `is_skipped`, `answered_at`, `updated_at` |
| `IntelligenceSource` | Monitored public/internal sources | `name`, `url`, `category`, `source_type`, `reason_for_inclusion`, `credibility_score`, `relevance_score`, `approval_status`, `monitoring_status`, `health_status`, `last_checked`, `last_successful_crawl` |
| `Competitor` | Discovered & custom rivals | `name`, `website`, `competitor_type`, `why_it_matters`, `monitoring_focus` |
| `IntelligenceSignal` | Analyzed & ranked signal records | `what_happened`, `evidence_snippet`, `is_verified`, `verification_status`, `why_it_matters`, `business_area`, `signal_polarity`, `urgency_level`, `recommended_action`, `internal_theme`, plus 7 individual scores & `total_score` |
| `InternalDocument` | Uploaded CSV/Excel/PDF/TXT files | `filename`, `file_type`, `file_size_bytes`, `extracted_summary`, `extracted_signals_count`, `theme_breakdown` |
| `IntelligenceBrief` | 10-section Monday Morning Briefs | `title`, `period_label`, `executive_summary`, `html_content`, `email_text`, `pdf_path`, `structured_payload` |
| `RecommendedAction` | Trackable weekly action items | `brief_id`, `action_title`, `rationale`, `owner_area`, `priority`, `status` (`OPEN`/`IN_PROGRESS`/`DONE`), `source_url` |
| `ScheduledJob` | APScheduler job metadata | `job_key`, `job_name`, `schedule_expr`, `timezone`, `last_run_at`, `next_run_at`, `last_status`, `last_error` |
| `SourceHealthReport` | Monthly source audit reports | `total_sources_checked`, `healthy_count`, `degraded_count`, `dead_count`, `blocked_count`, `inactive_count`, `duplicate_urls_count`, `recommendations`, `source_details` |
| `CrawlHistory` / `AuditLog` | Per-crawl & system audit trail | `source_id`, `status`, `http_status`, `items_found`, `items_saved`, `event_type`, `details` |

---

## 3. Security, SSRF Prevention & Polite Crawling

`backend/app/utils/source_validator.py` and `backend/app/utils/crawler.py` enforce:
1. **Scheme Restriction**: Only `http://` and `https://` URLs are permitted.
2. **SSRF Blocking**: Rejects `localhost`, `127.0.0.1`, `::1`, `169.254.169.254`, `.local`/`.internal` hostnames, literal private/reserved IPv4/IPv6 ranges, and DNS resolutions that point to private IPs (plus post-redirect URL re-validation).
3. **Robots.txt & Rate Limiting**: Checks `robots.txt` per host before fetching and enforces a minimum per-domain delay between consecutive requests.
4. **No Auth Bypass**: HTTP `401`, `403`, and `429` responses are gracefully recorded as `BLOCKED` without attempting circumvention.

---

## 4. Explainable 7-Dimension Ranking Formula

Each signal is scored `0–100` independently across seven dimensions in `backend/app/services/ranking_engine.py`:
- `source_reliability` (default weight `0.14`) — derived strictly from source domain/type credibility.
- `evidence_strength` (default weight `0.12`) — derived from verbatim snippet length, publication timestamp presence, and source reliability.
- `strategic_relevance` (default weight `0.22`) — company/industry/competitor keyword density (boosted for `INTERNAL` uploads).
- `business_impact` (default weight `0.20`) — commercial impact keyword density + polarity weight.
- `urgency_score` (default weight `0.14`) — time-sensitive/policy/pricing keyword signals.
- `recency_score` (default weight `0.10`) — age decay from publication/discovery timestamp (`<=2 days: 96`, `<=7 days: 88`, etc.).
- `novelty_score` (default weight `0.08`) — content hash change vs first-time discovery.

Weights are dynamically configurable via `/api/settings/weights` in the Settings page.
