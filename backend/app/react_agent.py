"""Pattern 1: one ReAct agent that holds every tool.

create_agent compiles a two-node LangGraph graph: a `model` node that calls Claude,
and a `tools` node that runs the tool calls Claude asked for. After each model turn a
conditional edge checks for tool calls: if there are any it goes to `tools` (then back
to `model`), if not the run ends. That loop is reason, act, observe, repeat."""

from langchain.agents import create_agent

from app.tools import ALL_TOOLS

SYSTEM_PROMPT = (
    "You are a helpful assistant with tools for dates and times, arithmetic, and notes. "
    "Use a tool whenever one fits; never guess a date, a time or a calculation."
)


def build(model):
    return create_agent(model, tools=ALL_TOOLS, system_prompt=SYSTEM_PROMPT, name="react_agent")
