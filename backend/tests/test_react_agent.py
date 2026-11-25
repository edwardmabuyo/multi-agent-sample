from fake_model import calls, scripted
from langchain_core.messages import AIMessage, HumanMessage

from app import react_agent
from app.path_recorder import PathRecorder


def test_graph_is_a_model_tools_loop():
    graph = react_agent.build(scripted()).get_graph()
    assert {"model", "tools"} <= set(graph.nodes)
    assert {(edge.source, edge.target) for edge in graph.edges} >= {("model", "tools"), ("tools", "model"), ("model", "__end__")}


def test_one_tool_call_then_an_answer():
    model = scripted(calls("multiply", a=6, b=7), AIMessage("6 times 7 is 42."))
    recorder = PathRecorder()

    result = react_agent.build(model).invoke({"messages": [HumanMessage("What is 6 times 7?")]}, config={"callbacks": [recorder]})

    # human, AI asking for the tool, the tool's result, AI answer: one turn of the loop
    assert [message.type for message in result["messages"]] == ["human", "ai", "tool", "ai"]
    assert result["messages"][2].content == "42.0"
    assert result["messages"][-1].text == "6 times 7 is 42."
    assert recorder.path == [
        {"agent": "react_agent", "tool": None, "input": "What is 6 times 7?", "output": "6 times 7 is 42."},
        {"agent": "react_agent", "tool": "multiply", "input": {"a": 6, "b": 7}, "output": "42.0"},
    ]


def test_a_tool_without_arguments_records_empty_input():
    recorder = PathRecorder()
    react_agent.build(scripted(calls("list_notes"), AIMessage("No notes."))).invoke(
        {"messages": [HumanMessage("Any notes?")]}, config={"callbacks": [recorder]}
    )
    assert recorder.path[1] == {"agent": "react_agent", "tool": "list_notes", "input": {}, "output": "No notes yet."}
