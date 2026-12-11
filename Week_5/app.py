"""Chat + tool-calling agent in plain Python and Streamlit (no LLM frameworks).

Talks to any OpenAI-compatible /chat/completions endpoint over plain HTTP
(OpenAI, Groq, OpenRouter, Ollama at http://localhost:11434/v1, ...).
The message list and the tool loop are written by hand below.
"""
import ast
import json
import math
import operator
import os
from datetime import datetime
from pathlib import Path

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1").rstrip("/")
API_KEY = os.getenv("LLM_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "llama3.1")
MAX_STEPS = 5  # safety cap on model <-> tool round trips per user turn
DATA_FILE = Path(__file__).parent / "data.json"

DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful assistant. Use the calculator for any arithmetic, "
    "lookup_order for order questions, and get_current_datetime for the date "
    "or time. Never guess values a tool can give you."
)

# ---------------------------------------------------------------- tools ----
_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCS = {"sqrt": math.sqrt, "abs": abs, "round": round,
          "sin": math.sin, "cos": math.cos, "log": math.log}
_CONSTS = {"pi": math.pi, "e": math.e}


def _eval(node):
    """Walk the AST and allow only numbers, + - * / // % **, and a few functions."""
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in _CONSTS:
        return _CONSTS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval(node.operand))
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in _FUNCS and not node.keywords):
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    raise ValueError("unsupported expression")


def calculator(expression: str) -> str:
    try:
        return str(_eval(ast.parse(expression, mode="eval")))
    except Exception as exc:  # bad syntax, division by zero, unsupported node...
        return f"Error: {exc}"


def lookup_order(order_id: str) -> str:
    try:
        orders = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        return f"Error reading data file: {exc}"
    order = orders.get(order_id.strip().upper())
    return json.dumps(order) if order else f"No order found with id '{order_id}'."


def get_current_datetime(timezone_note: str = "") -> str:
    return datetime.now().strftime("%A, %Y-%m-%d %H:%M:%S (server local time)")


TOOL_FUNCTIONS = {
    "calculator": calculator,
    "lookup_order": lookup_order,
    "get_current_datetime": get_current_datetime,
}

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "calculator",
        "description": "Evaluate a math expression. Supports + - * / // % **, "
                       "parentheses, sqrt, abs, round, sin, cos, log, pi, e.",
        "parameters": {"type": "object", "properties": {
            "expression": {"type": "string", "description": "e.g. '(12.5 * 4) / 3'"}},
            "required": ["expression"]}}},
    {"type": "function", "function": {
        "name": "lookup_order",
        "description": "Look up an order by id (like 'A1001') and return its "
                       "customer, items, total and status.",
        "parameters": {"type": "object", "properties": {
            "order_id": {"type": "string", "description": "Order id, e.g. 'A1001'"}},
            "required": ["order_id"]}}},
    {"type": "function", "function": {
        "name": "get_current_datetime",
        "description": "Get the current date and time.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
]


def run_tool(name: str, raw_args: str) -> str:
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return f"Error: unknown tool '{name}'"
    try:
        args = json.loads(raw_args or "{}")
        return str(func(**args))
    except Exception as exc:
        return f"Error running {name}: {exc}"


# ---------------------------------------------------------- model + loop ----
def call_model(messages, temperature, max_tokens):
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    payload = {"model": MODEL, "messages": messages, "temperature": temperature,
               "max_tokens": max_tokens, "tools": TOOL_SCHEMAS}
    resp = requests.post(f"{BASE_URL}/chat/completions", headers=headers,
                         json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]


def run_agent(system_prompt, temperature, max_tokens):
    """Send the whole history; execute tool calls; repeat until a plain answer."""
    history = st.session_state.messages
    for _ in range(MAX_STEPS):
        full = [{"role": "system", "content": system_prompt}] + history
        msg = call_model(full, temperature, max_tokens)
        entry = {"role": "assistant", "content": msg.get("content") or ""}
        if msg.get("tool_calls"):
            entry["tool_calls"] = msg["tool_calls"]
        history.append(entry)
        if not msg.get("tool_calls"):
            return
        for call in msg["tool_calls"]:
            result = run_tool(call["function"]["name"], call["function"]["arguments"])
            history.append({"role": "tool", "tool_call_id": call["id"],
                            "name": call["function"]["name"], "content": result})
    history.append({"role": "assistant",
                    "content": "Stopped: too many tool steps for one question."})


# ------------------------------------------------------------------- UI ----
st.set_page_config(page_title="Agent Chat", page_icon="🤖")
st.title("🤖 Agent Chat")

if "messages" not in st.session_state:
    st.session_state.messages = []  # history (system prompt is added per request)

with st.sidebar:
    st.header("Settings")
    system_prompt = st.text_area("System prompt", DEFAULT_SYSTEM_PROMPT, height=180)
    temperature = st.slider("Temperature", 0.0, 2.0, 0.7, 0.1)
    max_tokens = st.number_input("Max tokens", 16, 8192, 512, 16)
    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.caption(f"Model: {MODEL}")

for m in st.session_state.messages:
    if m["role"] == "user":
        st.chat_message("user").write(m["content"])
    elif m["role"] == "assistant":
        with st.chat_message("assistant"):
            for call in m.get("tool_calls", []):
                st.caption(f"🔧 {call['function']['name']}({call['function']['arguments']})")
            if m["content"]:
                st.write(m["content"])
    elif m["role"] == "tool":
        with st.chat_message("assistant"):
            st.caption(f"↳ {m['name']} returned: {m['content']}")

if prompt := st.chat_input("Ask something..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    try:
        with st.spinner("Thinking..."):
            run_agent(system_prompt, temperature, int(max_tokens))
    except requests.RequestException as exc:
        st.error(f"Model request failed: {exc}")
    st.rerun()
