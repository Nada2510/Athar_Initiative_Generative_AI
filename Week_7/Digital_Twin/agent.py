"""The agent loop: the model only asks; this code decides and executes."""
import logging

from openai import OpenAI

import config
from tools import BASIC_SCHEMAS, execute_tool

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("agent")


def make_client():
    if not config.API_KEY:
        raise RuntimeError("Set LLM_API_KEY (see README).")
    return OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)


def run_agent(user_message, history=None, system_prompt="You are a helpful assistant.",
              schemas=BASIC_SCHEMAS, max_iterations=config.MAX_ITERATIONS, client=None):
    client = client or make_client()
    allowed = {s["function"]["name"] for s in schemas}
    messages = [{"role": "system", "content": system_prompt}, *(history or []),
                {"role": "user", "content": user_message}]
    iteration = 0

    while iteration < max_iterations:
        iteration += 1
        message = client.chat.completions.create(
            model=config.MODEL, messages=messages, tools=schemas).choices[0].message
        if not message.tool_calls:
            return message.content or ""

        # The assistant message must come before its tool results.
        messages.append({
            "role": "assistant", "content": message.content,
            "tool_calls": [c.model_dump(exclude_none=True) for c in message.tool_calls]})

        for call in message.tool_calls:  # every call needs its own result
            name, arguments = call.function.name, call.function.arguments
            result = execute_tool(name, arguments, allowed)
            log.info("step=%d tool=%s args=%s result=%s", iteration, name, arguments, result)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    log.warning("Stopped after %d iterations", max_iterations)
    return "Sorry, I couldn't finish that within my step limit. Please try rephrasing."


if __name__ == "__main__":
    print(run_agent("What time is it in Cairo, and what is 17 * 23?"))
