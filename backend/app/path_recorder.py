"""Writes down the path a message takes: which agent ran, which tools it called, in order.

It is a LangChain callback handler, so LangGraph calls it as each run starts and ends.
Every agent built with create_agent(name=...) stamps its name on all the runs inside
it as metadata["lc_agent_name"]; that stamp is how each event knows its agent."""

from typing import Any
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage


class PathRecorder(BaseCallbackHandler):
    def __init__(self) -> None:
        self.path: list[dict] = []
        self._waiting: dict[UUID, dict] = {}  # run id -> step still waiting for its output

    def on_chain_start(self, serialized, inputs, *, run_id, metadata=None, **kwargs) -> None:
        agent = (metadata or {}).get("lc_agent_name")
        if agent and kwargs.get("name") == agent:  # the agent's own run, not one of its inner nodes
            self._start(run_id, agent, tool=None, given=_readable(inputs))

    def on_chain_end(self, outputs, *, run_id, **kwargs) -> None:
        self._finish(run_id, _readable(outputs))

    def on_tool_start(self, serialized, input_str, *, run_id, metadata=None, inputs=None, **kwargs) -> None:
        agent = (metadata or {}).get("lc_agent_name", "unknown")
        self._start(run_id, agent, tool=(serialized or {}).get("name"), given=input_str if inputs is None else inputs)

    def on_tool_end(self, output, *, run_id, **kwargs) -> None:
        self._finish(run_id, _readable(output))

    def on_tool_error(self, error, *, run_id, **kwargs) -> None:
        self._finish(run_id, f"error: {error}")

    def _start(self, run_id: UUID, agent: str, tool: str | None, given: Any) -> None:
        step = {"agent": agent, "tool": tool, "input": given, "output": None}
        self.path.append(step)
        self._waiting[run_id] = step

    def _finish(self, run_id: UUID, output: Any) -> None:
        if step := self._waiting.pop(run_id, None):
            step["output"] = output


def _readable(value: Any) -> Any:
    """Turn messages, graph states and Commands into short JSON-friendly values."""
    if isinstance(value, BaseMessage):
        return value.text
    update = getattr(value, "update", None)  # a Command returned by the Deep Agents task tool
    if isinstance(update, dict):
        value = update
    if isinstance(value, dict) and value.get("messages"):
        return _readable(value["messages"][-1])
    return value
