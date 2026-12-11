# Agent Chat (Streamlit, no LLM frameworks)

    pip install -r requirements.txt
    cp .env.example .env      # set model / endpoint
    streamlit run app.py

Tools: `calculator` (AST-based, no eval), `lookup_order` (data.json), `get_current_datetime`.
Works with any OpenAI-compatible endpoint with tool-calling support (Ollama, OpenAI, Groq...).
Try: "What's 15% of 89.99?", "Status of order A1002?", "What day is it today?"
