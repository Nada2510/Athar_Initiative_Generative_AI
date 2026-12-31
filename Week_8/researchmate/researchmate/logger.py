import json, os, re, time, uuid
from datetime import datetime, timezone
from pathlib import Path
from agents import RunHooks

LOG_DIR = Path(os.getenv("LOG_DIR", "logs"))
SECRET = re.compile(r"sk-[A-Za-z0-9_\-]{8,}")

def clean(value):
    text = value if isinstance(value, str) else json.dumps(value, default=str, ensure_ascii=False)
    pw = os.getenv("SMTP_PASSWORD")
    if pw:
        text = text.replace(pw, "[redacted]")
    return SECRET.sub("[redacted]", text)[:6000]

class RunLog:
    def __init__(self):
        self.run_id = uuid.uuid4().hex[:12]
        LOG_DIR.mkdir(exist_ok=True)
        self.path = LOG_DIR / f"{self.run_id}.jsonl"
        self.events = []

    def add(self, event, **data):
        row = {"run_id": self.run_id, "time": datetime.now(timezone.utc).isoformat(), "event": event}
        row.update({k: clean(v) if isinstance(v, (str, list, dict)) else v for k, v in data.items()})
        self.events.append(row)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

class Hooks(RunHooks):
    """Logs function tools and agent-as-tool calls, including nested start/end."""
    def __init__(self, log): self.log = log
    async def on_agent_start(self, context, agent):
        self.log.add("agent_start", agent=agent.name)
    async def on_tool_start(self, context, agent, tool):
        self.log.add("tool_start", agent=agent.name, tool=tool.name,
                     args=getattr(context, "tool_arguments", None))
    async def on_tool_end(self, context, agent, tool, result):
        self.log.add("tool_end", agent=agent.name, tool=tool.name, result=str(result))
