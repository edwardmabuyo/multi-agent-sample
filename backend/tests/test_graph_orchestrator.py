import json

import pytest
from fake_model import calls, scripted
from langchain_core.messages import AIMessage, HumanMessage

from app import graph_orchestrator
from app.path_recorder import PathRecorder


def router_says(agent: str, reason: str) -> AIMessage:
    """The structured choice the router node asks the model for."""
    return AIMessage(json.dumps({"agent": agent, "reason": reason}))


def test_router_choice_is_state_and_picks_the_node():
    model = scripted(router_says("notes_agent", "The user wants something remembered."), calls("save_note", text="buy milk"), AIMessage("Saved."))
    recorder = PathRecorder()

    result = graph_orchestrator.build(model).invoke({"messages": [HumanMessage("Remember to buy milk")]}, config={"callbacks": [recorder]})

    assert result["route"] == {"agent": "notes_agent", "reason": "The user wants something remembered."}
    assert result["messages"][-1].text == "Saved."
    assert [(step["agent"], step["tool"]) for step in recorder.path] == [("router", None), ("notes_agent", None), ("notes_agent", "save_note")]
    assert recorder.path[0]["output"] == {"route": result["route"]}


@pytest.mark.parametrize("agent", ["time_agent", "math_agent", "notes_agent"])
def test_each_choice_reaches_its_agent(agent):
    model = scripted(router_says(agent, "test"), AIMessage(f"answer from {agent}"))
    recorder = PathRecorder()

    result = graph_orchestrator.build(model).invoke({"messages": [HumanMessage("hi")]}, config={"callbacks": [recorder]})

    assert result["messages"][-1].text == f"answer from {agent}"
    assert [step["agent"] for step in recorder.path] == ["router", agent]


def test_graph_shape_router_then_one_agent():
    graph = graph_orchestrator.build(scripted()).get_graph()
    edges = {(edge.source, edge.target, edge.conditional) for edge in graph.edges}
    for agent in ["time_agent", "math_agent", "notes_agent"]:
        assert ("router", agent, True) in edges
        assert (agent, "__end__", False) in edges
