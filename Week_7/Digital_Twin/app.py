"""Gradio chat UI for the digital twin."""
import logging
from pathlib import Path

import gradio as gr

from agent import run_agent
from tools import TWIN_SCHEMAS

try:  # ZeroGPU Spaces refuse to start without one GPU function; this app never calls it.
    import spaces

    @spaces.GPU
    def zerogpu_placeholder():
        pass
except ImportError:
    pass

ABOUT = (Path(__file__).parent / "about_me.md").read_text(encoding="utf-8")

SYSTEM_PROMPT = f"""You are the digital twin of the person described in the bio below.
You are an AI, and you say so if asked. Speak in the first person, friendly and brief,
in the visitor's language.
Use only facts from the bio; never invent experience, opinions or contact details.
If the bio does not answer a question about me, call record_unknown_question, then say
you don't know and have noted it.
If a visitor wants to get in touch, ask for their name and email, then call
record_user_details. Never make up an email.

<bio>
{ABOUT}
</bio>"""


def as_text(content):
    if isinstance(content, str):
        return content
    return " ".join(p.get("text", "") for p in content if isinstance(p, dict))


def chat(message, history):
    past = [{"role": m["role"], "content": as_text(m["content"])} for m in history[-20:]]
    try:
        return run_agent(message[:2000], past, SYSTEM_PROMPT, TWIN_SCHEMAS)
    except Exception:
        logging.exception("Chat failed")
        return "Something went wrong on my side. Please try again in a minute."


demo = gr.ChatInterface(
    chat, title="Chat with Nada's digital twin",
    description="An AI version of me. Ask about my work, or leave your email.",
    examples=["What do you do?", "What have you built?", "How can I contact you?"],
    cache_examples=False)

if __name__ == "__main__":
    demo.launch()
