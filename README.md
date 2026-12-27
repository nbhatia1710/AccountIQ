# AccountIQ — AI-Powered CPG Account Intelligence & Sales Enablement Platform

**Tagline:** Turn public business signals into actionable sales opportunities.

## Overview
AccountIQ is a full-stack B2B account intelligence and sales enablement platform built for Consumer Packaged Goods (CPG/FMCG) sales, business development, and ABM teams. It transforms public company developments into evidence-backed account scores, explainable buying-intent signals, tailored sales strategies, personalized outreach, and executive PDF briefs.

## Architecture
```mermaid
flowchart LR
    UI[SaaS Web UI / Jinja2] --> API[FastAPI REST Layer]
    API --> Research[Public Research Engine]
    API --> Scoring[Deterministic Scoring Engine]
    API --> AI[AI Orchestrator: Demo / Ollama / OpenAI]
    API --> Reports[ReportLab PDF & CSV]
    Research --> DB[(SQLite + SQLAlchemy)]
    Scoring --> DB
    AI --> DB
```

## Quick Start (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.init_db
.\.venv\Scripts\python.exe -m scripts.seed_demo
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- **Dashboard:** http://127.0.0.1:8000
- **API Docs (Swagger):** http://127.0.0.1:8000/docs

## Operating Modes
1. **Offline Demo Mode (Default):** Requires no API keys or internet. Uses deterministic offline fixtures for 25 CPG accounts, 130+ synthetic evidence records, and 75 business signals.
2. **Local AI Mode (Ollama):** Configure `OPERATING_MODE=local`, `OLLAMA_BASE_URL`, and `OLLAMA_MODEL` in `.env`.
3. **Live AI Mode (OpenAI-Compatible):** Configure `OPERATING_MODE=live` and `LIVE_AI_API_KEY` in `.env`.

## Testing & Evaluation
```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m evaluation.runner
```

## License
MIT License — see [LICENSE](LICENSE).
