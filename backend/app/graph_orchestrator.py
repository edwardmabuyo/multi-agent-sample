"""Pattern 3: a hand-written LangGraph supervisor.

A router node asks the model for a structured choice (which agent, and why) and
writes it into the graph state. A conditional edge reads that choice and sends the
conversation to the chosen agent's node; each of those nodes is a ReAct agent over
its own tools. The decision is ordinary state, so it shows up in the trace and the UI."""

from typing import Literal

from langchain.agents import create_agent
from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field

from app.specialists import SPECIALISTS, SPECIALIST_NAMES


class Route(BaseModel):
    """The router's decision."""

    agent: Literal["time_agent", "math_agent", "notes_agent"] = Field(description="The agent that should answer the latest message.")
    reason: str = Field(description="One short sentence on why this agent fits.")


class State(MessagesState):
    route: dict  # the router's last decision: {"agent": ..., "reason": ...}


ROUTER_PROMPT = "Pick the one agent best suited to answer the user's latest message.\n\nAgents:\n" + "\n".join(
    f"- {specialist['name']}: {specialist['description']}" for specialist in SPECIALISTS
)


def build(model):
    router_model = model.with_structured_output(Route, method="json_schema")

    def router(state: State) -> dict:
        route = router_model.invoke([SystemMessage(ROUTER_PROMPT), *state["messages"]])
        return {"route": route.model_dump()}

    def chosen_agent(state: State) -> str:
        return state["route"]["agent"]

    graph = StateGraph(State)
    # The metadata stamp is how app/path_recorder.py spots this node, as it does agents.
    graph.add_node("router", router, metadata={"lc_agent_name": "router"})
    for specialist in SPECIALISTS:
        agent = create_agent(model, tools=specialist["tools"], system_prompt=specialist["system_prompt"], name=specialist["name"])
        graph.add_node(specialist["name"], agent)
        graph.add_edge(specialist["name"], END)
    graph.add_edge(START, "router")
    graph.add_conditional_edges("router", chosen_agent, SPECIALIST_NAMES)
    return graph.compile(name="graph_orchestrator")
