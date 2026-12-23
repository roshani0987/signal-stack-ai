# TESTING EVIDENCE — Signal Stack AI

## 1. Automated Unit & Integration Test Suite (`pytest`)

Run with:
```powershell
cd signal-stack-ai
pytest -v
```

### Verified Test Cases (`tests/test_signal_stack.py`)
1. `test_url_validation_ssrf_protection`: Verifies URL normalization and blocking of `localhost`, `127.0.0.1`, AWS metadata `169.254.169.254`, private RFC1918 IPs, and non-HTTP schemes.
2. `test_competitor_extraction_filters_noise_words`: Verifies noise/dictionary words (`Antonyms`, `December`, `Merriam`) are rejected while real platforms (`Yocket`, `IDP`) are extracted.
3. `test_company_creation_and_interview_and_source_discovery`: Verifies company creation, 10 initial interview questions, adaptive follow-up generation, answer editing without duplicate follow-ups, skipping confidential questions, profile sync, and context reassessment.
4. `test_interview_questions_adapt_across_industries`: Verifies EdTech (`MeetUniversity`) and FinTech (`Razorpay`) receive distinct industry-tailored question sets.
5. `test_source_approval_crawling_dedup_and_brief_pdf`: Verifies `PENDING -> APPROVED` workflow, SHA-256 deduplication on repeat crawl, internal CSV theme breakdown (`Lost-Deal Reason`, `Product Request`), and ReportLab PDF creation.
6. `test_crawler_handles_http_errors_gracefully`: Verifies HTTP 404 returns `DEAD` cleanly with zero fabricated items.
7. `test_deduplication_and_7_dimension_signal_scoring`: Verifies whitespace-normalized SHA-256 hashing and all 7 separate ranking scores.
8. `test_brief_never_invents_opportunities_when_empty`: Confirms zero fabricated opportunities when no records exist.
9. `test_scheduler_no_duplicate_jobs_on_restart`: Confirms APScheduler singleton IDs prevent duplicate jobs across restarts.
10. `test_fastapi_health_endpoint`: Confirms FastAPI `/health` returns HTTP 200.

---

## 2. Live 3-Company Multi-Industry Demonstration (`scripts/run_live_demos.py`)

Executed against live public websites, RSS feeds, Google News RSS, DuckDuckGo search, internal CSV uploads, and monthly health audits (`documentation/demo_run_output.json`):

| Metric | MeetUniversity (EdTech) | Razorpay (FinTech) | Practo (HealthTech) |
| :--- | :---: | :---: | :---: |
| **Discovered Competitors** | 8 | 6 | 7 |
| **Interview Questions** | 11 (10 + adaptive follow-up) | 11 (10 + adaptive follow-up) | 11 (10 + adaptive follow-up) |
| **Total Sources Discovered** | 37 | 34 | 44 |
| **Approved Active Sources** | **33** (Target >= 20) | 25 | 26 |
| **Total Genuine Signals** | **31** | **21** | **16** |
| **Total Signals Across Demos** | **68** (Target >= 30) | — | — |
| **Monday Morning Brief PDF** | Generated & Verified | Generated & Verified | Generated & Verified |
| **Source Health Audit** | 27/36 Healthy | 25/33 Healthy | 27/43 Healthy |
| **Context Reassessment** | Reassessed 37 sources | Supported | Supported |
