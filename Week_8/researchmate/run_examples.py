import asyncio
from dotenv import load_dotenv
load_dotenv()
from researchmate.orchestrator import research

CASES = [("Compare Python, Django, and FastAPI for enterprise applications.", False),
         ("What are the latest trends in Generative AI?", False),
         ("Which of those trends matter most for software teams?", False),
         ("Compare cloud platforms for deploying AI applications.", True),
         ("", False)]

async def main():
    for i, (q, fail) in enumerate(CASES, 1):
        r = await research(q, "demo-session", fail)
        print(i, r["run_id"], r.get("error", "ok"), r.get("failed", ""))
        with open(f"example_{i}.md", "w", encoding="utf-8") as f:
            f.write(r.get("report") or r.get("error", ""))

asyncio.run(main())
