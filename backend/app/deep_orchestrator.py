"""Pattern 2: a Deep Agents orchestrator with three sub-agents.

create_deep_agent builds the same model/tools loop as the ReAct agent and adds a
`task` tool. To delegate, the orchestrator calls task(subagent_type=<name>,
description=<the job>); the sub-agent runs in its own fresh context and its final
answer comes back as the tool result. Which name the model picks is guided by the
sub-agent descriptions (listed inside the task tool) and the rules below."""

from deepagents import create_deep_agent

from app.specialists import SPECIALISTS

SYSTEM_PROMPT = """You are an orchestrator. You do not answer from your own knowledge; you delegate with the task tool.

Routing rules:
- Dates, times, timezones, or days until a date: time_agent.
- Any calculation: math_agent.
- Saving or listing notes: notes_agent.
- If a message needs two of them, call each in turn, then combine their answers.
- If no rule fits, answer briefly yourself without calling a tool.

Never use the general-purpose sub-agent or the file tools. Reply in one or two sentences."""


def build(model):
    return create_deep_agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        subagents=SPECIALISTS,
        name="orchestrator",
    )
