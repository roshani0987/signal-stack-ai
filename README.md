# SIGNAL STACK AI — AI-Powered Company Intelligence & Executive Briefing Engine

**Signal Stack AI** is a full-stack business intelligence platform that transforms publicly available web information and internal business datasets into structured company profiles, ranked strategic signals, and executive-ready **Monday Morning Intelligence Briefs**.

Built with **React.js + Vite + Tailwind CSS + Recharts + Lucide Icons** on the frontend and **Python + FastAPI + SQLAlchemy + SQLite + APScheduler** on the backend, using only free, open-source tooling and an optional free-tier **Gemini API** adapter with a transparent deterministic fallback.

---

## Core Capabilities

1. **Automated Company Research Engine (`backend/app/services/company_research.py`):**
   - Validates public URLs with SSRF protection, crawls permitted public pages & `sitemap.xml`, and runs live DuckDuckGo + Google News searches.
   - Extracts descriptions, products/services, target customers, business model, industry positioning, and 5–10 competitors.
   - Strictly separates **Verified Facts**, **AI-Generated Interpretations**, and **Unverified Assumptions**.
2. **Adaptive 10-Question AI Founder Interview (`backend/app/services/interview_engine.py`):**
   - Generates 10 tailored questions per company across revenue, high-value customers, pain points, moats, competitors, market shifts, risks, growth goals, internal data, and weekly leadership decisions.
   - Asks one question at a time, remembers previous answers, avoids repeats, generates adaptive follow-ups, allows skipping confidential questions, supports editing answers later, and updates the Company Intelligence Profile.
3. **4-Pillar Signal Stack (`CUSTOMERS`, `COMPETITORS`, `MARKET`, `INTERNAL`):**
   - **Customer Intelligence:** Complaints, unmet needs, expectations, reviews, community threads, sentiment, and alternatives.
   - **Competitor Intelligence:** 5–10 rivals tracked across pricing changes, product launches, partnerships, positioning, expansion, and reviews.
   - **Market Intelligence:** Industry news, regulations, government policies, economic trends, opportunities, and risks.
   - **Internal Intelligence:** Upload `.csv`, `.xlsx`/`.xls`, `.pdf`, or `.txt` files to extract Customer Feedback, Sales Objections, Product Requests, and Lost-Deal Reasons.
4. **Dynamic Source Discovery & Polite Web Monitoring (`backend/app/services/source_discovery.py`, `backend/app/utils/crawler.py`):**
   - Discovers 20+ verifiable public sources (homepage, sitemap pages, RSS/Atom feeds, Google News RSS, review/community threads, competitor websites, regulatory feeds) with explicit relevance justifications.
   - Respects `robots.txt`, per-domain rate limits, SSRF blocks, and SHA-256 content deduplication.
5. **Explainable 7-Dimension Signal Ranking (`backend/app/services/ranking_engine.py`):**
   - Scores every signal 0–100 across `source_reliability`, `evidence_strength`, `strategic_relevance`, `business_impact`, `urgency_score`, `recency_score`, and `novelty_score`.
6. **10-Section Monday Morning Executive Brief (`backend/app/services/brief_engine.py`, `backend/app/utils/pdf_export.py`):**
   - Generates, saves, prints, and exports ReportLab PDF briefings strictly grounded in stored evidence. Never fabricates developments when a category has zero verified signals.
7. **APScheduler Automation (`backend/app/scheduler/`):**
   - Weekly monitoring & brief generation job + Monthly source health audit generating `SourceHealthReport` records, plus manual trigger endpoints.
8. **14-Page White-Background SaaS UI (`frontend/src/pages/`):**
   - Clean white background (`#FFFFFF`) with purple & electric-blue gradient accents, collapsible sidebar, global search, live activity notifications, and Recharts analytics.

---

## Project Structure

```text
signal-stack-ai/
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── vite.config.js
│   └── src/
│       ├── assets/
│       ├── components/
│       ├── hooks/
│       ├── layouts/
│       ├── pages/             # All 14 application pages
│       ├── services/
│       ├── App.jsx
│       └── main.jsx
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── api/routes.py
│       ├── core/{config.py,database.py}
│       ├── models/entities.py # All 12 core ORM models + CrawlHistory & AuditLog
│       ├── schemas/api_schemas.py
│       ├── services/
│       ├── scheduler/
│       ├── utils/
│       └── main.py
├── scripts/run_live_demos.py  # MeetUniversity + Razorpay + Practo live verification
├── tests/test_signal_stack.py
├── .env.example
├── .gitignore
├── README.md
├── TECHNICAL_DOCUMENTATION.md
├── COST_STATEMENT.md
├── TESTING.md
└── DEMO_GUIDE.md
```

---

## Local Setup & Running Instructions

### 1. Backend Setup
```powershell
cd signal-stack-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
Copy-Item .env.example .env
```
*(Leave `GEMINI_API_KEY=` blank in `.env` for zero-cost Rule-Based Fallback mode, or add your free Gemini API key.)*

### 2. Populate Live 3-Company Demo Data (Optional)
```powershell
python scripts/run_live_demos.py
```

### 3. Run FastAPI Backend Server
```powershell
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
Swagger API docs: `http://127.0.0.1:8000/docs`

### 4. Run React + Vite Frontend (in a second terminal)
```powershell
cd signal-stack-ai/frontend
npm install
npm run dev
```
Open the SaaS app at `http://localhost:5173`.

### 5. Run Automated Tests
```powershell
cd signal-stack-ai
pytest -v
```
