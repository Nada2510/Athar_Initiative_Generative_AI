import os
import requests


def api_post(path, payload):
    """Plain HTTP call to any OpenAI-compatible API (Ollama by default)."""
    base = os.getenv("API_BASE_URL") or "http://localhost:11434/v1"
    headers = {"Authorization": f"Bearer {os.getenv('API_KEY') or 'ollama'}"}
    response = requests.post(f"{base.rstrip('/')}/{path}", json=payload, headers=headers, timeout=180)
    response.raise_for_status()
    return response.json()


def embed(texts):
    model = os.getenv("EMBED_MODEL") or "nomic-embed-text"
    data = api_post("embeddings", {"model": model, "input": texts})["data"]
    return [item["embedding"] for item in data]
