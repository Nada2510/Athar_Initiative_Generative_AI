---
title: Digital Twin
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
---

# Digital twin agent (Week 7)

The model only requests tools; `agent.py` executes them through an allow-listed DISPATCH dict.

## Run locally
    pip install -r requirements.txt
    export LLM_API_KEY=your-key      # PowerShell: $env:LLM_API_KEY="your-key"
    python test_agent.py             # offline checks
    python agent.py                  # Parts 1-2: live demo of get_time + calculate
    python app.py                    # Part 3: chat UI

## Deploy to Hugging Face Spaces
1. Edit about_me.md (it is used in a public app, so keep private details out).
2. Create a new Space with the Gradio SDK, visibility Public.
   Gradio Spaces need PRO, except that free accounts in good standing can host up to 2 on ZeroGPU.
3. In Settings, under "Variables and secrets", add the secret LLM_API_KEY.
   For a non-OpenAI provider also add LLM_BASE_URL and LLM_MODEL.
   For notifications add NTFY_TOPIC (a long, hard-to-guess name), or PUSHOVER_TOKEN and PUSHOVER_USER.
4. Upload all these files (never a .env file).
5. Test it, then submit the Space URL.
