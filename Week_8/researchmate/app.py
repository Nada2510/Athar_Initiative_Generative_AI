import os, uuid
from dotenv import load_dotenv
load_dotenv()
import gradio as gr
from researchmate.orchestrator import research

async def run(question, sid, fail):
    r = await research(question, sid, fail)
    ev = r["log"].events
    tokens = sum(e.get("total_tokens", 0) for e in ev)
    status = r.get("error") or "Research complete."
    status += f"\n\nRun `{r['run_id']}`, {r['seconds']} s, {tokens} tokens (successful agent runs)."
    if r.get("trace_url"):
        status += f" [OpenAI trace]({r['trace_url']})"
    return (status, r.get("report", ""),
            {k: r[k].model_dump() for k in ("plan", "analysis") if k in r} | {"findings": r.get("findings", [])},
            "\n".join(f"{n}. [{t}]({u})" for u, (n, t) in r.get("sources", {}).items()),
            r.get("email", ""), ev, str(r["log"].path))

with gr.Blocks(title="ResearchMate") as demo:
    sid = gr.State(lambda: uuid.uuid4().hex)
    gr.Markdown("# ResearchMate\nAsk a question and get a sourced report.")
    q = gr.Textbox(label="Research question", lines=2)
    fail = gr.Checkbox(label="Simulate a search failure (testing)")
    with gr.Row():
        go = gr.Button("Start research", variant="primary")
        new = gr.Button("New session")
    status = gr.Markdown()
    with gr.Tab("Report"): report = gr.Markdown()
    with gr.Tab("Plan and analysis"): details = gr.JSON()
    with gr.Tab("Sources"): sources = gr.Markdown()
    with gr.Tab("Email"): email = gr.Textbox(show_label=False, lines=20)
    with gr.Tab("Execution trace"): events = gr.JSON()
    with gr.Tab("Log file"): logfile = gr.File()
    outputs = [status, report, details, sources, email, events, logfile]
    go.click(run, [q, sid, fail], outputs)
    new.click(lambda: (uuid.uuid4().hex, "", "New session started.", "", None, "", "", None, None),
              None, [sid, q] + outputs)

if __name__ == "__main__":
    pw = os.getenv("APP_PASSWORD")
    demo.launch(auth=("user", pw) if pw else None)
