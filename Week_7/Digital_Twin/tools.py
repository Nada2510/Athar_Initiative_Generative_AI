"""Hand-written tool schemas, the Python functions, and safe dispatch."""
import ast
import json
import operator
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

import config


def schema(name, description, properties):
    """Wraps a hand-written JSON schema in the API envelope. All fields are required."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties,
                       "required": list(properties), "additionalProperties": False}}}


BASIC_SCHEMAS = [
    schema("get_time", "Get the current date and time in an IANA timezone.",
           {"timezone": {"type": "string", "description": "e.g. Africa/Cairo"}}),
    schema("calculate", "Evaluate an arithmetic expression using + - * / // % ** and parentheses.",
           {"expression": {"type": "string", "description": "e.g. (3 + 4) * 2"}}),
]

TWIN_SCHEMAS = [
    schema("record_user_details", "Record a visitor who wants to be contacted and gave an email.",
           {"email": {"type": "string", "description": "The visitor's email address"},
            "name": {"type": "string", "description": "The visitor's name, or 'unknown'"}}),
    schema("record_unknown_question", "Record a question that the bio does not answer.",
           {"question": {"type": "string", "description": "The unanswered question"}}),
]


def get_time(timezone):
    return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M:%S %Z")


OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.UAdd: operator.pos, ast.USub: operator.neg,
}


def _evaluate(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        result = node.value
    elif isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        result = OPERATORS[type(node.op)](_evaluate(node.operand))
    elif isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        result = OPERATORS[type(node.op)](left, right)
    else:
        raise ValueError("only numbers and arithmetic operators are allowed")
    if isinstance(result, complex) or abs(result) > 1e100:
        raise ValueError("result is out of range")
    return result


def calculate(expression):
    if len(expression) > 200:
        raise ValueError("expression too long")
    return str(_evaluate(ast.parse(expression, mode="eval").body))


def push(message):
    """Send a push notification; print if no service is configured."""
    try:
        if config.PUSHOVER_TOKEN and config.PUSHOVER_USER:
            requests.post("https://api.pushover.net/1/messages.json", timeout=10, data={
                "token": config.PUSHOVER_TOKEN, "user": config.PUSHOVER_USER,
                "message": message}).raise_for_status()
        elif config.NTFY_TOPIC:
            requests.post(f"https://ntfy.sh/{config.NTFY_TOPIC}", timeout=10,
                          data=message.encode("utf-8")).raise_for_status()
        else:
            print(f"[push] {message}", flush=True)
            return "printed"
        return "sent"
    except requests.RequestException as error:
        # Do not include the URL: it can contain the private topic name.
        print(f"[push failed: {type(error).__name__}] {message}", flush=True)
        return "failed"


def record_user_details(email, name):
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Error: that does not look like a valid email address."
    status = push(f"New contact: {name[:100]} <{email[:200]}>")
    return f"Contact details recorded (notification {status})."


def record_unknown_question(question):
    status = push(f"Unanswered question: {question[:500]}")
    return f"Question recorded (notification {status})."


DISPATCH = {
    "get_time": get_time,
    "calculate": calculate,
    "record_user_details": record_user_details,
    "record_unknown_question": record_unknown_question,
}


def execute_tool(name, arguments, allowed):
    """Run one tool call. Always returns a string, including for every error."""
    if name not in DISPATCH or name not in allowed:
        return f"Error: unknown tool '{name}'."
    try:
        return str(DISPATCH[name](**json.loads(arguments or "{}")))
    except Exception as error:
        return f"Error: {type(error).__name__}: {error}"
