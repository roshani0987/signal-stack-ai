# COST STATEMENT — Signal Stack AI

Signal Stack AI is engineered to operate at **$0.00 infrastructure and API cost** using open-source libraries and genuinely free service tiers.

| Layer | Technology / Service | Tier & Cost | Notes |
| :--- | :--- | :--- | :--- |
| **Frontend UI** | React.js, Vite, Tailwind CSS, Recharts, Lucide React | Free / MIT & Open Source (\$0) | Runs locally in browser via Vite dev server or static build |
| **Backend API** | Python 3.13, FastAPI, Uvicorn, Pydantic | Free / Open Source (\$0) | Runs locally on CPU with < 250 MB RAM |
| **Database** | SQLite + SQLAlchemy ORM | Free / Public Domain (\$0) | Zero external database server required |
| **Web Research & Crawling** | Requests, BeautifulSoup4, Trafilatura, Feedparser, DuckDuckGo (`ddgs`), Google News RSS | Free (\$0) | Uses public webpages, sitemaps, and public RSS syndication |
| **AI Reasoning** | Configurable Gemini API (`gemini-2.0-flash`) + Built-in Rule-Based Fallback | Free Tier / \$0 Offline Fallback | Works completely offline/free with zero paid API keys |
| **Automation** | APScheduler (in-process cron) | Free / MIT (\$0) | No external Celery/Redis/cloud cron required |
| **File Ingestion & PDF** | Pandas, OpenPyXL, PyPDF, ReportLab | Free / Open Source (\$0) | Local parsing & local PDF generation |

**Total Monthly Recurring Cost (Local / Self-Hosted Free Tier): \$0.00**
