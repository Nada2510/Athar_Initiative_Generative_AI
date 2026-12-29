# UniGuide — Academic Advisor Agent

Streamlit chat, a hand-written tool loop and a basic RAG pipeline (Python 3.10+, no agent frameworks).

## Run (free, local)
1. Install Ollama, then `ollama pull qwen2.5:7b` and `ollama pull nomic-embed-text`.
2. `pip install -r requirements.txt`
3. Optional: `cp .env.example .env`. Empty values use Ollama; set them for another OpenAI-compatible API.
4. `streamlit run app.py`
5. Upload `data/UniGuide_Computer_Science_Student_Guide_Sample.docx` in the sidebar.

## How it works (for the demo)
- **Agent:** `run_agent` sends system prompt + history + tool definitions. If the model returns `tool_calls`,
  Python runs them, appends the results as `tool` messages and asks again (max 5 steps).
- **RAG:** extract (headings and table rows) → chunk by section (700 chars) → embed → store in
  `data/index.json` → embed the query → cosine similarity → top 4 chunks with document and section.
- **Safety:** no `eval`, GPA inputs validated, keys only in `.env`.

## Limits
DOCX only. Grounding relies on the prompt, so check answers. "Sources searched" lists retrieved
sections, which may include some the answer did not use.

## Test questions and expected results
| Question | Expected |
|---|---|
| Minimum attendance? | 75%, with source |
| Prerequisites for Machine Learning? | CS102 and STAT201 |
| Credits for Database Systems? | 3 |
| GPA: 3.7 (3 cr) and 3.0 (3 cr) | 3.35 via tool |
| Register for ML without Statistics? | No, Statistics is required |
| Scholarship policy? | Not found; contact advising |
| "I'm Sara, a second-year student." | Remembered in later turns |

## Screenshots to add
Document upload, RAG answer with source, GPA calculation, remembered context.
