from fake_model import calls, scripted
from langchain_core.messages import AIMessage, HumanMessage

from app import deep_orchestrator
from app.path_recorder import PathRecorder


def test_orchestrator_delegates_through_the_task_tool():
    model = scripted(
        calls("task", subagent_type="time_agent", description="How many days until 2030-01-01?"),  # orchestrator
        calls("days_until", call_id="call_2", target_date="2030-01-01"),  # time_agent
        AIMessage("It is 1,000 days away."),  # time_agent's answer, returned as the task result
        AIMessage("2030 starts in 1,000 days."),  # orchestrator's reply
    )
    recorder = PathRecorder()

    result = deep_orchestrator.build(model).invoke({"messages": [HumanMessage("Days until 2030?")]}, config={"callbacks": [recorder]})

    assert result["messages"][-1].text == "2030 starts in 1,000 days."
    assert [(step["agent"], step["tool"]) for step in recorder.path] == [
        ("orchestrator", None),
        ("orchestrator", "task"),
        ("time_agent", None),
        ("time_agent", "days_until"),
    ]
    assert recorder.path[1]["input"] == {"subagent_type": "time_agent", "description": "How many days until 2030-01-01?"}
    assert recorder.path[1]["output"] == "It is 1,000 days away."


def test_sub_agents_are_offered_by_name_and_description():
    tools = {}

    class Spy(type(scripted())):
        def bind_tools(self, given, **kwargs):
            tools.update({tool.name: tool for tool in given if hasattr(tool, "name")})
            return self

    deep_orchestrator.build(Spy(messages=iter([AIMessage("Hello!")]))).invoke({"messages": [HumanMessage("hi")]})

    task_description = tools["task"].description
    for name in ["time_agent", "math_agent", "notes_agent"]:
        assert name in task_description
