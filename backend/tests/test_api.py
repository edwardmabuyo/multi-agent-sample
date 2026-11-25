from fake_model import calls, scripted
from langchain_core.messages import AIMessage

from app.api import create_app


def post(client, message, mode="react", session_id="s1"):
    return client.post("/chat", json={"message": message, "mode": mode, "session_id": session_id})


def test_chat_returns_reply_path_and_no_trace_without_keys():
    client = create_app(scripted(calls("add", a=2, b=3), AIMessage("2 + 3 = 5"))).test_client()

    response = post(client, "What is 2 + 3?")

    assert response.status_code == 200
    assert response.get_json() == {
        "reply": "2 + 3 = 5",
        "path": [
            {"agent": "react_agent", "tool": None, "input": "What is 2 + 3?", "output": "2 + 3 = 5"},
            {"agent": "react_agent", "tool": "add", "input": {"a": 2, "b": 3}, "output": "5.0"},
        ],
        "trace_url": None,
    }


def test_graph_mode_path_starts_with_the_router():
    model = scripted(AIMessage('{"agent": "math_agent", "reason": "It is arithmetic."}'), AIMessage("4"))
    body = post(create_app(model).test_client(), "2 + 2?", mode="graph").get_json()

    assert body["reply"] == "4"
    assert body["path"][0] == {
        "agent": "router",
        "tool": None,
        "input": "2 + 2?",
        "output": {"route": {"agent": "math_agent", "reason": "It is arithmetic."}},
    }


def test_each_message_stands_alone():
    seen = []

    class Spy(type(scripted())):
        def _generate(self, messages, *args, **kwargs):
            seen.append([message.type for message in messages])
            return super()._generate(messages, *args, **kwargs)

    client = create_app(Spy(messages=iter([AIMessage("Hi Ada."), AIMessage("I don't know.")]))).test_client()
    post(client, "I am Ada.")
    post(client, "Who am I?")

    assert seen[1] == ["system", "human"]  # no earlier turns: no memory between messages


def test_bad_requests_are_rejected():
    client = create_app(scripted()).test_client()
    assert post(client, "hi", mode="nope").status_code == 400
    assert post(client, "   ").status_code == 400


def test_model_errors_come_back_as_json():
    client = create_app(scripted()).test_client()  # no scripted replies: the model call fails
    response = post(client, "hi")
    assert response.status_code == 502
    assert "error" in response.get_json()
