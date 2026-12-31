import asyncio, json, time
from urllib.parse import urlsplit
from agents import Runner, SQLiteSession, trace, gen_trace_id
from .agents_def import *
from .logger import RunLog, Hooks

MAX_LEN = 500

def validate(q):
    q = (q or "").strip()
    if len(q) < 10:
        raise ValueError("Enter a research question of at least 10 characters.")
    if len(q) > MAX_LEN:
        raise ValueError(f"Keep the question under {MAX_LEN} characters.")
    return q

def norm(url):
    p = urlsplit(url.strip())
    return f"{p.netloc.lower().removeprefix('www.')}{p.path.rstrip('/')}"

def web_calls(result):
    calls = []
    for item in result.new_items:
        raw = getattr(item, "raw_item", None)
        if getattr(raw, "type", "") == "web_search_call":
            calls.append(raw.model_dump())
    return calls

async def step(log, agent, task, **kw):
    start = time.perf_counter()
    log.add("agent_input", agent=agent.name, input=task)
    try:
        res = await asyncio.wait_for(
            Runner.run(agent, task, hooks=Hooks(log), max_turns=8, **kw), timeout=180)
    except Exception as e:
        log.add("agent_end", agent=agent.name, status="failure",
                seconds=round(time.perf_counter() - start, 2), error=f"{type(e).__name__}: {e}")
        raise
    for call in web_calls(res):
        log.add("hosted_tool", agent=agent.name, tool="web_search", result=call)
    u = res.context_wrapper.usage
    out = res.final_output
    log.add("agent_end", agent=agent.name, status="success",
            seconds=round(time.perf_counter() - start, 2),
            output=out.model_dump() if hasattr(out, "model_dump") else str(out),
            input_tokens=u.input_tokens, output_tokens=u.output_tokens, total_tokens=u.total_tokens)
    return res

async def research(question, session_id="default", simulate_failure=False):
    log = RunLog()
    result = {"run_id": log.run_id, "log": log}
    start = time.perf_counter()
    try:
        question = validate(question)
        trace_id = gen_trace_id()
        log.add("run_start", question=question, session_id=session_id, trace_id=trace_id)
        result["trace_url"] = f"https://platform.openai.com/traces/trace?trace_id={trace_id}"
        with trace("ResearchMate", trace_id=trace_id, group_id=session_id):
            session = SQLiteSession(session_id, "sessions.db")
            plan = (await step(log, planner, question, session=session)).final_output
            plan.tasks = plan.tasks[:5]
            result["plan"] = plan
            runs = await asyncio.gather(*[
                step(log, failing_researcher if simulate_failure and i == 0 else researcher,
                     t.model_dump_json())
                for i, t in enumerate(plan.tasks)], return_exceptions=True)
            sources, findings, failed, dropped = {}, [], [], 0
            for task, run in zip(plan.tasks, runs):
                if isinstance(run, BaseException):
                    failed.append(task.title)
                    continue
                seen = {norm(s["url"]) for c in web_calls(run)
                        for s in (c.get("action") or {}).get("sources") or [] if s.get("url")}
                for f in run.final_output.findings:
                    if norm(f.source_url) not in seen:
                        dropped += 1
                        log.add("unverified_claim_dropped", claim=f.claim, url=f.source_url)
                        continue
                    n = sources.setdefault(f.source_url, (len(sources) + 1, f.source_title))[0]
                    findings.append({"source": n, "task": task.title, "claim": f.claim})
            result.update(failed=failed, dropped=dropped, findings=findings, sources=sources)
            if not findings:
                raise RuntimeError("No sourced findings were retrieved. Try again or rephrase.")
            payload = json.dumps({"question": question, "findings": findings,
                                  "failed_tasks": failed}, ensure_ascii=False)
            analysis = (await step(log, analyst, payload)).final_output
            result["analysis"] = analysis
            rep = (await step(log, writer, payload + "\nANALYSIS: " + analysis.model_dump_json())).final_output
            md = f"# {rep.title}\n\n## Introduction\n{rep.introduction}\n\n"
            md += "".join(f"## {s.heading}\n{s.body}\n\n" for s in rep.main_findings)
            md += f"## Conclusion\n{rep.conclusion}\n\n"
            if failed:
                md += f"**Incomplete research.** These tasks failed: {', '.join(failed)}\n\n"
            md += "## References\n" + "\n".join(f"{n}. [{t}]({u})" for u, (n, t) in sources.items())
            result["report"] = md
            try:
                result["email"] = str((await step(log, emailer, md)).final_output)
            except Exception as e:
                result["email"] = f"Email step failed: {type(e).__name__}. The report is still available."
            await session.add_items([{"role": "assistant",
                                      "content": f"Report summary: {rep.title}. {rep.conclusion}"}])
    except Exception as e:
        result["error"] = str(e) if isinstance(e, (ValueError, RuntimeError)) else f"Run failed: {type(e).__name__}"
        log.add("run_error", error=f"{type(e).__name__}: {e}")
    result["seconds"] = round(time.perf_counter() - start, 2)
    log.add("run_end", status="failure" if "error" in result else "success", seconds=result["seconds"])
    return result
