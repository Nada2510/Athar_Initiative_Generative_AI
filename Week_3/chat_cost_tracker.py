import argparse
import csv
import os
import sys
import time
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone

import tiktoken
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # reads OPENAI_API_KEY from .env into the environment

# ---------------------------------------------------------------------------
# Pricing: USD per 1,000,000 tokens.
# ---------------------------------------------------------------------------
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "cached_input": 0.075, "output": 0.60},
    "gpt-4o":      {"input": 2.50, "cached_input": 1.25,  "output": 10.00},
    "gpt-6-luna":  {"input": 0.10, "cached_input": 0.01, "output": 0.50},
}
LOG_FILE = "usage_log.csv"


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------
@dataclass
class UsageRecord:
    timestamp: str
    model: str
    prompt_tokens: int
    cached_tokens: int
    completion_tokens: int
    reasoning_tokens: int
    total_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float
    latency_s: float
    est_prompt_tokens: int  # local estimate made before the call


@dataclass
class Session:
    records: list = field(default_factory=list)

    def add(self, rec: UsageRecord):
        self.records.append(rec)
        self._append_csv(rec)

    @staticmethod
    def _append_csv(rec: UsageRecord):
        new_file = not os.path.exists(LOG_FILE)
        with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(asdict(rec).keys()))
            if new_file:
                writer.writeheader()
            writer.writerow(asdict(rec))

    def summary(self) -> str:
        if not self.records:
            return "No calls made."
        n = len(self.records)
        tot_in = sum(r.prompt_tokens for r in self.records)
        tot_out = sum(r.completion_tokens for r in self.records)
        tot_cost = sum(r.total_cost for r in self.records)
        avg_lat = sum(r.latency_s for r in self.records) / n
        return (
            f"\n=== Session summary ===\n"
            f"Calls:             {n}\n"
            f"Prompt tokens:     {tot_in:,}\n"
            f"Completion tokens: {tot_out:,}\n"
            f"Total cost:        ${tot_cost:.6f}\n"
            f"Avg cost / call:   ${tot_cost / n:.6f}\n"
            f"Avg latency:       {avg_lat:.2f}s\n"
            f"Log file:          {LOG_FILE}"
        )


# ---------------------------------------------------------------------------
# Token estimation (before the call)
# ---------------------------------------------------------------------------
def estimate_prompt_tokens(messages: list, model: str) -> int:
    """Approximate prompt tokens locally. The API's usage field is authoritative."""
    try:
        enc = tiktoken.encoding_for_model(model)
    except KeyError:
        enc = tiktoken.get_encoding("o200k_base")
    total = 3  # reply priming
    for m in messages:
        total += 3  # per-message overhead
        for value in m.values():
            total += len(enc.encode(str(value)))
    return total


# ---------------------------------------------------------------------------
# Cost calculation (after the call)
# ---------------------------------------------------------------------------
def compute_cost(model: str, prompt_tokens: int, cached_tokens: int,
                 completion_tokens: int):
    # Match exact name, or the longest known prefix (e.g. "gpt-4o-2024-08-06")
    price = PRICING.get(model)
    if price is None:
        matches = [k for k in PRICING if model.startswith(k)]
        if matches:
            price = PRICING[max(matches, key=len)]
    if price is None:
        return 0.0, 0.0, 0.0  # unknown model: tokens are still logged

    uncached = prompt_tokens - cached_tokens
    input_cost = (uncached * price["input"]
                  + cached_tokens * price["cached_input"]) / 1_000_000
    output_cost = completion_tokens * price["output"] / 1_000_000
    return input_cost, output_cost, input_cost + output_cost


# ---------------------------------------------------------------------------
# Main call wrapper
# ---------------------------------------------------------------------------
def chat(client: OpenAI, session: Session, model: str, messages: list,
         **kwargs) -> str:
    est = estimate_prompt_tokens(messages, model)

    start = time.perf_counter()
    response = client.chat.completions.create(
        model=model, messages=messages, **kwargs
    )
    latency = time.perf_counter() - start

    usage = response.usage
    prompt_details = getattr(usage, "prompt_tokens_details", None)
    completion_details = getattr(usage, "completion_tokens_details", None)
    cached = (getattr(prompt_details, "cached_tokens", 0) or 0) if prompt_details else 0
    reasoning = (getattr(completion_details, "reasoning_tokens", 0) or 0) if completion_details else 0

    in_cost, out_cost, total_cost = compute_cost(
        response.model, usage.prompt_tokens, cached, usage.completion_tokens
    )

    rec = UsageRecord(
        timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        model=response.model,
        prompt_tokens=usage.prompt_tokens,
        cached_tokens=cached,
        completion_tokens=usage.completion_tokens,
        reasoning_tokens=reasoning,
        total_tokens=usage.total_tokens,
        input_cost=in_cost,
        output_cost=out_cost,
        total_cost=total_cost,
        latency_s=round(latency, 3),
        est_prompt_tokens=est,
    )
    session.add(rec)

    print(
        f"\n--- Usage ---\n"
        f"Model:        {rec.model}\n"
        f"Prompt:       {rec.prompt_tokens:,} (est. {est:,}, cached {cached:,})\n"
        f"Completion:   {rec.completion_tokens:,} (reasoning {reasoning:,})\n"
        f"Total tokens: {rec.total_tokens:,}\n"
        f"Cost:         ${total_cost:.6f} "
        f"(in ${in_cost:.6f} + out ${out_cost:.6f})\n"
        f"Latency:      {latency:.2f}s"
    )
    if rec.model not in PRICING and not any(rec.model.startswith(k) for k in PRICING):
        print(f"Warning: no pricing configured for '{rec.model}'. Cost shown as $0.")

    return response.choices[0].message.content


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Chat API with cost tracking")
    parser.add_argument("--model", default="gpt-6-luna")
    parser.add_argument("--prompt", default="Explain the CIA triad in two sentences.")
    parser.add_argument("--prompt-file", help="Text file, one prompt per line")
    parser.add_argument("--system", default="You are a concise, helpful assistant.")
    parser.add_argument("--max-tokens", type=int, default=2000)
    parser.add_argument("--temperature", type=float, default=None,
                        help="Only sent if set (some models reject it)")
    args = parser.parse_args()

    if not os.getenv("OPENAI_API_KEY"):
        sys.exit("OPENAI_API_KEY not found. Add it to your .env file.")
    client = OpenAI()  # reads OPENAI_API_KEY from the environment
    session = Session()

    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as f:
            prompts = [line.strip() for line in f if line.strip()]
    else:
        prompts = [args.prompt]

    for prompt in prompts:
        messages = [
            {"role": "system", "content": args.system},
            {"role": "user", "content": prompt},
        ]
        print(f"\n>>> {prompt}")
        try:
        
            extra = {}
            if args.temperature is not None:
                extra["temperature"] = args.temperature
            answer = chat(
                client, session, args.model, messages,
                max_completion_tokens=args.max_tokens, **extra,
            )
            print(f"\n{answer}")
        except Exception as e:
            print(f"Request failed: {e}")

    print(session.summary())


if __name__ == "__main__":
    main()