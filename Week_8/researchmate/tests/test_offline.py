"""Runs the workflow with Runner.run faked: no API key or network needed."""
import asyncio
from types import SimpleNamespace as NS
from agents import set_tracing_disabled
from researchmate import orchestrator as o
from researchmate.models import *
set_tracing_disabled(True)

async def fake(agent, task, **kw):
    items = []
    if agent is o.failing_researcher:
        raise ConnectionError("outage")
    if agent is o.researcher:
        call = NS(type="web_search_call", model_dump=lambda: {"action": {"sources": [{"url": "https://a.org/x"}]}})
        items = [NS(raw_item=call)]
        out = ResearchFindings(task_title="t", findings=[
            Finding(claim="real", source_url="https://a.org/x", source_title="A"),
            Finding(claim="invented", source_url="https://fake.org", source_title="F")])
    elif agent is o.planner:
        out = ResearchPlan(objective="o", tasks=[ResearchTask(title=n, query=n, information_needed=n) for n in "ab"])
    elif agent is o.analyst:
        out = Analysis(key_points=[], similarities=[], differences=[], trends=[], gaps_and_conflicts=[])
    elif agent is o.writer:
        out = Report(title="T", introduction="i", main_findings=[], conclusion="c")
    else:
        out = "PREVIEW"
    usage = NS(input_tokens=1, output_tokens=1, total_tokens=2)
    return NS(final_output=out, new_items=items, context_wrapper=NS(usage=usage))

o.Runner.run = fake
r = asyncio.run(o.research("A valid test question", "test", True))
assert "error" not in r and r["failed"] == ["a"] and r["dropped"] == 1 and "a.org" in r["report"]
assert "error" in asyncio.run(o.research(""))
print("All offline checks passed")
