"""Offline checks with a fake model (no API key needed): python test_agent.py"""
from types import SimpleNamespace as NS

from agent import run_agent
from tools import DISPATCH, execute_tool

ALL = set(DISPATCH)


class Call:
    def __init__(self, id, name, args):
        self.id, self.function = id, NS(name=name, arguments=args)

    def model_dump(self, **_):
        return {"id": self.id, "type": "function",
                "function": {"name": self.function.name, "arguments": self.function.arguments}}


class FakeClient:
    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, messages, **_):
        self.seen = list(messages)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        return NS(choices=[NS(message=reply)])


assert execute_tool("calculate", '{"expression": "(3+4)*2"}', ALL) == "14"
for bad in ["__import__('os')", "9**9**9", "1/0"]:
    assert execute_tool("calculate", '{"expression": "%s"}' % bad, ALL).startswith("Error")
assert execute_tool("globals", "{}", ALL).startswith("Error: unknown")
assert execute_tool("get_time", "not json", ALL).startswith("Error")

two = NS(content=None, tool_calls=[Call("a", "calculate", '{"expression": "2+2"}'),
                                   Call("b", "nope", "{}")])
done = NS(content="done", tool_calls=None)
fake = FakeClient(two, done)
assert run_agent("hi", client=fake) == "done"
assert [m["role"] for m in fake.seen] == ["system", "user", "assistant", "tool", "tool"]
assert "step limit" in run_agent("loop", client=FakeClient(two), max_iterations=3)
print("All checks passed")
