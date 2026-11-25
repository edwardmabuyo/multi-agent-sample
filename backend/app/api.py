"""The Flask API: POST /chat runs one message through the pattern the UI picked.

Request:  {"message": str, "mode": "react" | "deep" | "graph", "session_id": str}
Response: {"reply": str, "path": [{"agent", "tool", "input", "output"}, ...], "trace_url": str | None}
"""

from flask import Flask, jsonify, request
from langchain_core.messages import AIMessage, HumanMessage

from app import deep_orchestrator, graph_orchestrator, react_agent, tracing
from app.llm import bedrock_model
from app.path_recorder import PathRecorder

PATTERNS = {"react": react_agent.build, "deep": deep_orchestrator.build, "graph": graph_orchestrator.build}
USER_ID = "local-user"  # what Langfuse shows as the user; there is no login here


def create_app(model=None) -> Flask:
    """`flask --app app.api run` finds this factory by name. Tests pass a fake model."""
    app = Flask(__name__)
    model = model or bedrock_model()
    agents = {mode: build(model) for mode, build in PATTERNS.items()}
    conversations: dict[str, list] = {}  # session_id -> earlier turns, kept as plain text

    @app.post("/chat")
    def chat():
        body = request.get_json(silent=True) or {}
        message, mode = str(body.get("message", "")).strip(), body.get("mode", "react")
        session_id = str(body.get("session_id") or "default")
        if not message or mode not in agents:
            return jsonify(error=f"Send a message and a mode, one of {sorted(agents)}."), 400

        earlier = conversations.setdefault(session_id, [])
        recorder = PathRecorder()
        try:
            with tracing.trace(f"chat-{mode}", message=message, session_id=session_id, user_id=USER_ID) as trace:
                result = agents[mode].invoke(
                    {"messages": [*earlier, HumanMessage(message)]},
                    config={"callbacks": [recorder, *trace.callbacks]},
                )
                trace.output = reply = result["messages"][-1].text
        except Exception as error:  # expired AWS credentials end up here, for example
            return jsonify(error=f"{type(error).__name__}: {error}", path=recorder.path), 502

        earlier += [HumanMessage(message), AIMessage(reply)]
        return jsonify(reply=reply, path=recorder.path, trace_url=trace.url)

    return app
