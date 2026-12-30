import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Any OpenAI-compatible provider works: set the base URL and model to match your key.
API_KEY = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
BASE_URL = os.getenv("LLM_BASE_URL") or None
MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
MAX_ITERATIONS = 8

PUSHOVER_TOKEN = os.getenv("PUSHOVER_TOKEN")
PUSHOVER_USER = os.getenv("PUSHOVER_USER")
NTFY_TOPIC = os.getenv("NTFY_TOPIC")
