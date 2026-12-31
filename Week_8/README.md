---
title: ResearchMate
sdk: gradio
app_file: app.py
---
# ResearchMate

## Setup (Python 3.10+)
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env        # add your NEW OpenAI key
    python -m tests.test_offline
    python app.py
    python run_examples.py      # example reports + logs/ for submission

## Architecture
    question -> validate -> Planner (SQLiteSession) -> Researchers (asyncio.gather)
             -> source check -> Analyst (Conflict Checker as tool) -> Writer -> Email

- Code-based orchestration (`orchestrator.py`), with Pydantic data between agents (`models.py`).
- Function tool: `send_email` (preview unless SMTP is set). Hosted tool: web search.
- Tracing: OpenAI Traces dashboard plus `logs/<run_id>.jsonl`.
- A failed search task is reported and the others continue.
- Claims whose URL was not retrieved by search are dropped. This checks the URL, not that the page supports the claim.

## Deploy to Hugging Face Spaces
1. Create a Gradio Space and upload these files (never `.env`).
2. In Settings, add the secrets `OPENAI_API_KEY` and `APP_PASSWORD` (login name: `user`).
3. Logs and sessions reset on restart unless persistent storage is added.

## Submission checklist
- [ ] Run `run_examples.py`; include `example_*.md` and `logs/`
- [ ] Screenshots of the app, report and OpenAI trace
- [ ] Short demo video of the agents and orchestration
