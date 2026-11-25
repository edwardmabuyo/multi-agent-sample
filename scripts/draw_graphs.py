"""Print each pattern's compiled LangGraph graph as Mermaid (the README's diagrams).

No AWS call is made and no credentials are needed: building a graph only wires it up.
Run: make graphs"""

import sys
from pathlib import Path

from langchain_aws import ChatBedrockConverse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import deep_orchestrator, graph_orchestrator, react_agent  # noqa: E402
from app.llm import DEFAULT_MODEL_ID  # noqa: E402

model = ChatBedrockConverse(model=DEFAULT_MODEL_ID, region_name="us-east-1")
for title, module, xray in [
    ("react_agent.py", react_agent, False),
    ("deep_orchestrator.py", deep_orchestrator, False),
    ("graph_orchestrator.py", graph_orchestrator, False),
    ("graph_orchestrator.py, inside each agent node (xray)", graph_orchestrator, True),
]:
    print(f"{title}\n\n```mermaid\n{module.build(model).get_graph(xray=xray).draw_mermaid()}```\n")
