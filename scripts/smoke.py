"""Send three sample messages through every pattern and print the path each took.

Calls the Flask app in-process (no server needed) with the real Claude model on
Bedrock, so it needs AWS credentials in the root .env. Run: make smoke"""

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.api import create_app  # noqa: E402  (after the path tweak)
from app.llm import bedrock_model  # noqa: E402

SAMPLES = [
    "What is (12 + 30) * 2?",
    "How many days until 2027-01-01?",
    "Remember that the demo is on Friday.",
]
MODES = ["react", "deep", "graph"]


def summary(path: list[dict]) -> str:
    """The path in one line: who ran, and which tools, in order."""
    return " → ".join(f"{step['agent']}.{step['tool']}" if step["tool"] else step["agent"] for step in path)


def main() -> None:
    model = bedrock_model()  # stops with a clear message if .env has no AWS keys
    print(f"model: {model.model_id}")
    client = create_app(model).test_client()
    session_id = f"smoke-{uuid.uuid4().hex[:8]}"  # one Langfuse session for the whole run
    table = []
    for message in SAMPLES:
        row = [message]
        for mode in MODES:
            body = client.post("/chat", json={"message": message, "mode": mode, "session_id": session_id}).get_json()
            print(f"\n[{mode}] {message}")
            for step in body.get("path", []):
                print(f"  {step['agent']:<13} {step['tool'] or '(agent)':<13} in={step['input']!r:.70}  out={step['output']!r:.70}")
            print(f"  reply: {body.get('reply') or body.get('error')}")
            if body.get("trace_url"):
                print(f"  trace: {body['trace_url']}")
            row.append(summary(body.get("path", [])))
        table.append(row)

    print("\n| Message | react | deep | graph |\n|---|---|---|---|")
    for row in table:
        print("| " + " | ".join(row) + " |")


if __name__ == "__main__":
    main()
