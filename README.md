# Multi-agent chat

A small chat app for learning three ways to wire agents together on **LangGraph**: one ReAct agent, a **Deep Agents** orchestrator with sub-agents, and a hand-written LangGraph supervisor. The model is Claude on **AWS Bedrock**, and every message can be traced in **Langfuse**. The code is short so you can read all of it.

```mermaid
flowchart LR
    browser["Browser<br/>React chat · frontend/"] -- "POST /chat {message, mode, session_id}" --> flask["Flask<br/>backend/app/api.py"]
    flask -- "mode = react" --> reactMode["react_agent.py<br/>one agent, every tool"]
    flask -- "mode = deep" --> deepMode["deep_orchestrator.py<br/>create_deep_agent + 3 sub-agents"]
    flask -- "mode = graph" --> graphMode["graph_orchestrator.py<br/>router node + 3 agent nodes"]
    reactMode & deepMode & graphMode --> tools["backend/app/tools/<br/>time · math · notes"]
    reactMode & deepMode & graphMode -- "ChatBedrockConverse" --> bedrock[("AWS Bedrock<br/>Claude")]
    flask -. "callbacks: spans, tools, generations" .-> langfuse[("Langfuse<br/>traces")]
    flask -- "{reply, path, trace_url}" --> browser
```

| Mode | File | Who decides which agent works | How |
|---|---|---|---|
| `react` | [react_agent.py](backend/app/react_agent.py) | nobody: one agent holds all 8 tools | the model picks **tools**, not agents |
| `deep` | [deep_orchestrator.py](backend/app/deep_orchestrator.py) | the orchestrator model | it calls the `task` tool with a sub-agent name |
| `graph` | [graph_orchestrator.py](backend/app/graph_orchestrator.py) | a router node | structured output written into graph state, read by a conditional edge |

![The chat in graph mode: the path panel shows the router's choice, the agent and its tool call](docs/ui-graph-mode.jpg)

---

## Run it

1. **Paste your AWS credentials into `.env`** in the project root (copy `.env.example`). Temporary credentials expire after about 12 hours: paste fresh ones, including `AWS_SESSION_TOKEN`, and restart the backend.

   | Variable | Example |
   |---|---|
   | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` | from your AWS access portal |
   | `AWS_REGION` | `us-east-1` |
   | `BEDROCK_MODEL_ID` | `global.anthropic.claude-opus-5-5` (the default when empty) or `us.anthropic.claude-haiku-5-5` for cheaper runs |
   | `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` | optional, step 5 |

2. **Install** (Python 3.12 venv in `.venv`, npm packages in `frontend/node_modules`):

   ```bash
   make install
   ```

   This uses [uv](https://docs.astral.sh/uv/). Without uv: `python3.12 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt && (cd frontend && npm install)`.

3. **Run the backend** (Flask on http://localhost:5001):

   ```bash
   make backend
   ```

4. **Run the front end** in a second terminal, then open http://localhost:5173:

   ```bash
   make frontend
   ```

5. **Get Langfuse keys** (optional: without them everything runs, with no trace link).
   - Langfuse Cloud: sign up at [cloud.langfuse.com](https://cloud.langfuse.com) (EU) or [us.cloud.langfuse.com](https://us.cloud.langfuse.com) (US), create a project, then **Project settings → API Keys → Create new API keys**. Set `LANGFUSE_HOST` to the address you signed up at.
   - Self-hosted: follow Langfuse's [Docker Compose guide](https://langfuse.com/self-hosting/deployment/docker-compose) (it uses the official [docker-compose.yml](https://github.com/langfuse/langfuse/blob/main/docker-compose.yml)); then `LANGFUSE_HOST=http://localhost:3000`.
   - Restart `make backend`. Each reply then carries a link to its trace.

Other commands:

| Command | What it does | Needs AWS? |
|---|---|---|
| `make test` | 31 tests; a scripted fake model drives every agent | no |
| `make smoke` | sends three sample messages through each mode and prints each path ([scripts/smoke.py](scripts/smoke.py)) | yes |
| `make models` | lists the Claude ids your account can call ([scripts/list_models.py](scripts/list_models.py)) | yes |
| `make graphs` | prints each compiled graph as Mermaid, the source of the diagrams below ([scripts/draw_graphs.py](scripts/draw_graphs.py)) | no |

`make models` prints inference profile ids such as `global.anthropic.claude-opus-5-5` or `us.anthropic.claude-sonnet-5-5`: put one in `BEDROCK_MODEL_ID`. The prefix picks the routing: `global.` can use any region (no surcharge), `us.`/`eu.`/`jp.` keep traffic in that geography. The AWS CLI equivalent:

```bash
aws bedrock list-inference-profiles --region us-east-1 --query "inferenceProfileSummaries[?contains(inferenceProfileId, 'anthropic')].inferenceProfileId"
```

---

## Start reading here

Read the files in this order. Each file is under 60 lines.

1. [tools/time_tools.py](backend/app/tools/time_tools.py): a tool is just a function. Its name, type hints and docstring become the schema the model sees.
2. [react_agent.py](backend/app/react_agent.py): the base loop that the other two patterns build on.
3. [specialists.py](backend/app/specialists.py): the three sub-agents. Both orchestrators use them, so they differ only in how they choose one.
4. [deep_orchestrator.py](backend/app/deep_orchestrator.py), then [graph_orchestrator.py](backend/app/graph_orchestrator.py): two ways of choosing.
5. [api.py](backend/app/api.py), [path_recorder.py](backend/app/path_recorder.py) and [tracing.py](backend/app/tracing.py): how one request runs and gets observed.

All three patterns share one interface: the input is `{"messages": [HumanMessage]}`, and the reply is the last message of the output ([api.py:35](backend/app/api.py#L35)).

---

## Pattern 1: one ReAct agent

The model node calls Claude with all eight tools bound. If Claude asks for tools, the dotted edge goes to the `tools` node, which runs them and loops back. When Claude answers without a tool call, the run ends. Reason, act, observe, repeat.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	model(model)
	tools(tools<hr/><small><em>__tools = current_date, current_time, days_until, add, multiply, evaluate, save_note, list_notes</em></small>)
	__end__([<p>__end__</p>]):::last
	__start__ --> model;
	model -.-> __end__;
	model -.-> tools;
	tools -.-> model;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

*Generated by `make graphs` from the compiled graph. Dotted edges are conditional.*

- [react_agent.py:8](backend/app/react_agent.py#L8): `create_agent` from `langchain.agents`, the replacement for LangGraph's deprecated `create_react_agent`.
- [react_agent.py:19](backend/app/react_agent.py#L19): one call builds and compiles the whole graph; `name="react_agent"` labels every run inside it.
- [tools/\_\_init\_\_.py:10](backend/app/tools/__init__.py#L10): `ALL_TOOLS`, the eight plain functions this agent holds.
- [math_tools.py:30](backend/app/tools/math_tools.py#L30): `evaluate` walks the parsed expression itself instead of calling `eval()`, and returns errors as text. The agent's tool node re-raises exceptions other than bad arguments.
- [factory.py:1905](.venv/lib/python3.12/site-packages/langchain/agents/factory.py#L1905) (installed LangChain): where `name` becomes `metadata["lc_agent_name"]` on every run, the stamp the path panel reads.

---

## Pattern 2: Deep Agents orchestrator

`create_deep_agent` builds the same model/tools loop, plus middleware and built-in tools: files (`ls`, `read_file`, …) and `task`. To delegate, the orchestrator calls `task(subagent_type="math_agent", description="…")`. The sub-agent runs as its own small agent in a fresh context, sees only that description, and its last message comes back as the tool result. The sub-agents don't appear in the graph below because they run inside the `tools` node.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	model(model)
	tools(tools<hr/><small><em>__tools = ls, read_file, write_file, edit_file, delete, glob, grep, execute, task</em></small>)
	_ParentNotifierMiddleware\2eafter_agent(_ParentNotifierMiddleware.after_agent)
	PatchToolCallsMiddleware\2ebefore_agent(PatchToolCallsMiddleware.before_agent)
	__end__([<p>__end__</p>]):::last
	PatchToolCallsMiddleware\2ebefore_agent --> model;
	__start__ --> PatchToolCallsMiddleware\2ebefore_agent;
	model -.-> _ParentNotifierMiddleware\2eafter_agent;
	model -.-> tools;
	tools -.-> model;
	_ParentNotifierMiddleware\2eafter_agent --> __end__;
	model -.-> model;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

*Generated by `make graphs`. The `…Middleware` nodes are Deep Agents housekeeping (repairing dangling tool calls, notifying a parent agent).*

- [deep_orchestrator.py:13](backend/app/deep_orchestrator.py#L13): the system prompt. Its routing rules ([lines 15–20](backend/app/deep_orchestrator.py#L15-L20)) are plain words.
- [deep_orchestrator.py:22](backend/app/deep_orchestrator.py#L22): tells the model to leave the built-in general-purpose sub-agent and the file tools alone.
- [deep_orchestrator.py:26](backend/app/deep_orchestrator.py#L26): `create_deep_agent(model=…, system_prompt=…, subagents=…, name="orchestrator")`.
- [deep_orchestrator.py:29](backend/app/deep_orchestrator.py#L29): `subagents=SPECIALISTS` hands over the three sub-agent specs.
- [specialists.py:10](backend/app/specialists.py#L10): one spec with `name` ([L11](backend/app/specialists.py#L11)), `description` ([L12](backend/app/specialists.py#L12)), `system_prompt` ([L13](backend/app/specialists.py#L13)) and its own `tools` ([L14](backend/app/specialists.py#L14)). Current Deep Agents calls the prompt key `system_prompt`; older articles say `prompt`.
- [subagents.py:536](.venv/lib/python3.12/site-packages/deepagents/middleware/subagents.py#L536) (installed Deep Agents): the `task` tool's description. The sub-agent names and descriptions are listed inside it, which is how the model learns about them.
- [subagents.py:930](.venv/lib/python3.12/site-packages/deepagents/middleware/subagents.py#L930): the sub-agent's whole input is `[HumanMessage(description)]`, a fresh context.
- [subagents.py:933](.venv/lib/python3.12/site-packages/deepagents/middleware/subagents.py#L933): `def task(description, subagent_type, runtime)`, the tool the orchestrator calls.

---

## Pattern 3: LangGraph supervisor

A hand-written `StateGraph`. The `router` node asks Claude for a `Route` (`agent` + `reason`) and writes it into the state. A conditional edge reads `state["route"]["agent"]` and goes to that node. Each agent node is a compiled ReAct agent from Pattern 1 over its own tools, and then the graph ends.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	router(router<hr/><small><em>lc_agent_name = router</em></small>)
	time_agent(time_agent)
	math_agent(math_agent)
	notes_agent(notes_agent)
	__end__([<p>__end__</p>]):::last
	__start__ --> router;
	router -.-> math_agent;
	router -.-> notes_agent;
	router -.-> time_agent;
	math_agent --> __end__;
	notes_agent --> __end__;
	time_agent --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

<details>
<summary>The same graph with each agent node opened up (<code>get_graph(xray=True)</code>)</summary>

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	router(router<hr/><small><em>lc_agent_name = router</em></small>)
	__end__([<p>__end__</p>]):::last
	__start__ --> router;
	router -.-> math_agent\3a__start__;
	router -.-> notes_agent\3a__start__;
	router -.-> time_agent\3a__start__;
	math_agent\3a__end__ --> __end__;
	notes_agent\3a__end__ --> __end__;
	time_agent\3a__end__ --> __end__;
	subgraph time_agent
	time_agent\3a__start__(<p>__start__</p>)
	time_agent\3amodel(model)
	time_agent\3atools(tools<hr/><small><em>__tools = current_date, current_time, days_until</em></small>)
	time_agent\3a__end__(<p>__end__</p>)
	time_agent\3a__start__ --> time_agent\3amodel;
	time_agent\3amodel -.-> time_agent\3a__end__;
	time_agent\3amodel -.-> time_agent\3atools;
	time_agent\3atools -.-> time_agent\3amodel;
	end
	subgraph math_agent
	math_agent\3a__start__(<p>__start__</p>)
	math_agent\3amodel(model)
	math_agent\3atools(tools<hr/><small><em>__tools = add, multiply, evaluate</em></small>)
	math_agent\3a__end__(<p>__end__</p>)
	math_agent\3a__start__ --> math_agent\3amodel;
	math_agent\3amodel -.-> math_agent\3a__end__;
	math_agent\3amodel -.-> math_agent\3atools;
	math_agent\3atools -.-> math_agent\3amodel;
	end
	subgraph notes_agent
	notes_agent\3a__start__(<p>__start__</p>)
	notes_agent\3amodel(model)
	notes_agent\3atools(tools<hr/><small><em>__tools = save_note, list_notes</em></small>)
	notes_agent\3a__end__(<p>__end__</p>)
	notes_agent\3a__start__ --> notes_agent\3amodel;
	notes_agent\3amodel -.-> notes_agent\3a__end__;
	notes_agent\3amodel -.-> notes_agent\3atools;
	notes_agent\3atools -.-> notes_agent\3amodel;
	end
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

</details>

- [graph_orchestrator.py:18](backend/app/graph_orchestrator.py#L18): `Route`, the router's answer shape. `agent` is a `Literal` of the three names, so the model can't make one up.
- [graph_orchestrator.py:25](backend/app/graph_orchestrator.py#L25): the graph state: the messages plus the router's last `route`.
- [graph_orchestrator.py:29](backend/app/graph_orchestrator.py#L29): the router prompt, built from the same descriptions Deep Agents uses.
- [graph_orchestrator.py:35](backend/app/graph_orchestrator.py#L35): `with_structured_output(Route, method="json_schema")` uses Bedrock's native JSON-schema output. The newest Claude models reject a forced tool choice, the other way to get structured output.
- [graph_orchestrator.py:37](backend/app/graph_orchestrator.py#L37): the router node: one model call, and its return value ([L39](backend/app/graph_orchestrator.py#L39)) is a state update.
- [graph_orchestrator.py:41](backend/app/graph_orchestrator.py#L41): `chosen_agent`, the edge function. It only reads the state.
- [graph_orchestrator.py:46](backend/app/graph_orchestrator.py#L46): the router node, stamped so the path panel lists it.
- [graph_orchestrator.py:48](backend/app/graph_orchestrator.py#L48): each specialist becomes a `create_agent` graph, added as a node ([L49](backend/app/graph_orchestrator.py#L49)) with an edge to the end ([L50](backend/app/graph_orchestrator.py#L50)).
- [graph_orchestrator.py:52](backend/app/graph_orchestrator.py#L52): `add_conditional_edges("router", chosen_agent, …)`, the decision as wiring.

---

## How the orchestrator decides

| | Deep Agents orchestrator | LangGraph supervisor |
|---|---|---|
| Where the choice is made | inside the model's turn: it calls the `task` tool | in a dedicated `router` node |
| What steers it | the system prompt's rules + each sub-agent's `description` (listed in the `task` tool) | the router prompt (built from the same descriptions) + the `Route` schema |
| What the choice looks like | a tool call: `task(subagent_type, description)` | data: `state["route"] = {"agent", "reason"}` |
| Can it pick two agents, or none? | yes: it may call `task` twice, or answer itself | no: exactly one agent per message, by construction |
| What the sub-agent sees | only the `description` the orchestrator wrote | the user's message |
| Where you see it | the `task` span in the trace; `orchestrator called task` in the path panel | the `router` span's output; `router ran` in the path panel |

**One message through the Deep Agents orchestrator** (from the real smoke run):

```mermaid
sequenceDiagram
    participant API as api.py
    participant O as orchestrator (model node)
    participant T as task tool
    participant S as time_agent
    participant X as time tools
    API->>O: "How many days until 2027-01-01?"
    Note over O: reads its routing rules and the<br/>sub-agent descriptions inside the task tool
    O->>T: task(subagent_type="time_agent",<br/>description="Calculate how many days remain from today's date until 2027-01-01…")
    T->>S: fresh context: only the description
    S->>X: current_date()
    X-->>S: 2026-11-26 (Thursday)
    S->>X: days_until("2027-01-01")
    X-->>S: 36 days
    S-->>T: "There are 36 days from today until 2027-01-01…"
    T-->>O: tool result
    O-->>API: "There are 36 days until 2027-01-01, counting from today's date, 2026-11-26."
```

**The same message through the LangGraph supervisor:**

```mermaid
sequenceDiagram
    participant API as api.py
    participant R as router node
    participant E as conditional edge
    participant S as time_agent node
    participant X as time tools
    API->>R: state.messages = ["How many days until 2027-01-01?"]
    R->>R: model.with_structured_output(Route)
    Note over R: state.route = {agent: "time_agent",<br/>reason: "Counting days remaining until a date…"}
    R->>E: chosen_agent(state) → "time_agent"
    E->>S: the same messages
    S->>X: days_until("2027-01-01")
    X-->>S: 36 days
    S-->>API: "There are 36 days until 2027-01-01."
```

**Which agent each mode picked**: from a real `make smoke` run on Bedrock on 2026-11-26 with `us.anthropic.claude-haiku-5-5`, each message on its own. The default `global.anthropic.claude-opus-5-5` was also checked with one message in `deep` and `graph`; both routed `What is 17 * 23?` to `math_agent`, which called `multiply`.

| Message | `react` | `deep` | `graph` |
|---|---|---|---|
| What is (12 + 30) * 2? | react_agent → `evaluate` | orchestrator → `task` → **math_agent** → `evaluate` | router → **math_agent** → `evaluate` |
| How many days until 2027-01-01? | react_agent → `days_until` | orchestrator → `task` → **time_agent** → `current_date` → `days_until` | router → **time_agent** → `days_until` |
| Remember that the demo is on Friday. | react_agent → `save_note` | orchestrator → `task` → **notes_agent** → `save_note` → `list_notes` | router → **notes_agent** → `save_note` |

All three routed every message to the right specialist. The Deep Agents sub-agents did a little more than asked (checking the date, listing notes) because they only see the orchestrator's rewritten `description`, not the user's words.

---

## How the path panel is built

The side panel is a LangChain callback handler. LangGraph calls it as each run starts and ends, and the panel lists, in order, every agent run and every tool call.

- [path_recorder.py:19](backend/app/path_recorder.py#L19): `on_chain_start` fires for every graph, node and runnable. [L21](backend/app/path_recorder.py#L21) keeps only an agent's own run: its name equals its `lc_agent_name` stamp.
- [path_recorder.py:27](backend/app/path_recorder.py#L27): `on_tool_start`. The stamp in `metadata` says which agent called the tool, even inside a Deep Agents sub-agent.
- [path_recorder.py:51](backend/app/path_recorder.py#L51): the `task` tool returns a LangGraph `Command`; the reply text is inside its `update`.
- [api.py:37](backend/app/api.py#L37): the recorder and the Langfuse handler ride in the same `callbacks` list.
- [App.jsx:94](frontend/src/App.jsx#L94): the panel draws `reply.path`, one step per entry.

---

## Reading a trace in Langfuse

One chat message is one trace. You'll see this tree (graph mode shown):

```mermaid
flowchart TD
    T["Trace: chat-graph<br/>session_id · user_id = local-user · input · output"]
    T --> G["graph_orchestrator<br/>(chain)"]
    G --> R["router (chain)<br/>output: route = {agent, reason}"]
    R --> RG["ChatBedrockConverse<br/>(generation: prompt, JSON answer, tokens)"]
    G --> A["math_agent (agent)"]
    A --> M1["model (chain)"] --> G1["ChatBedrockConverse (generation)<br/>asks for evaluate"]
    A --> TL["tools (chain)"] --> TO["evaluate (tool)<br/>input · output"]
    A --> M2["model (chain)"] --> G2["ChatBedrockConverse (generation)<br/>final answer"]
```

| Level | Created by |
|---|---|
| The trace and its root span (`chat-<mode>`, input, output) | [tracing.py:34](backend/app/tracing.py#L34) `start_as_current_observation`, output set at [L38](backend/app/tracing.py#L38) |
| `session_id` and `user_id` on every span | [tracing.py:35](backend/app/tracing.py#L35) `propagate_attributes` (sessions group the messages of one page load) |
| Agent, node and graph spans | the Langfuse `CallbackHandler` added at [tracing.py:36](backend/app/tracing.py#L36), passed to the run at [api.py:37](backend/app/api.py#L37); one span per LangGraph run |
| Tool spans | the same handler's tool callback, for each tool the `tools` node runs (and the `task` tool in deep mode) |
| Generations (prompt, completion, tokens, latency) | the same handler's model callback, for each `ChatBedrockConverse` call |
| The link in the UI | [tracing.py:40](backend/app/tracing.py#L40) `get_trace_url()`, sent back at [api.py:43](backend/app/api.py#L43) |

The tree above is what the handler builds from these callbacks. It hasn't been checked against a live Langfuse yet, because the Langfuse keys weren't in `.env` when this was built. **Trace link:** after your first traced message, paste its URL here: _(none yet)_.

In deep mode, look for the `task` tool span: the sub-agent's whole run (its own model and tool spans) nests under it.

---

## What to change next

1. **Add a sub-agent.** Write a tool in `backend/app/tools/` (say `convert_units`), add a fourth entry to [`SPECIALISTS`](backend/app/specialists.py#L9), and add its name to the `Literal` at [graph_orchestrator.py:21](backend/app/graph_orchestrator.py#L21). Both orchestrators pick it up, and the graph diagram (`make graphs`) gains a node.
2. **Change a description and watch routing change.** Edit math_agent's description at [specialists.py:18](backend/app/specialists.py#L18) to *"Does arithmetic, including counting the days until a date"*, then ask *"How many days until 2027-01-01?"* in `graph` and `deep` modes. The router only has descriptions to go on. The Deep Agents orchestrator also has its rules at [deep_orchestrator.py:16](backend/app/deep_orchestrator.py#L16), so compare which one moves.
3. **Swap the router for a keyword rule.** Replace the body of `router` at [graph_orchestrator.py:37](backend/app/graph_orchestrator.py#L37) with:

   ```python
   text = state["messages"][-1].text.lower()
   agent = "math_agent" if any(c in text for c in "+-*/") else "notes_agent" if "remember" in text or "note" in text else "time_agent"
   return {"route": {"agent": agent, "reason": "keyword rule"}}
   ```

   Routing gets instant and free, the router generation disappears from the trace, and *"What's 2 plus 2?"* goes to the wrong agent.

---

## Worth knowing

- **No chat memory.** Each message runs on its own; `session_id` only groups traces. The first smoke run replayed earlier turns as plain text, and agents that couldn't see the tool calls behind old answers started "correcting" correct ones. To add memory, give the graphs a LangGraph checkpointer and pass `thread_id`. In graph mode, don't replay one agent's tool calls to the router: Bedrock rejects `toolUse` blocks in a request that sends no tools.
- **Credentials come only from `.env`.** [llm.py:9](backend/app/llm.py#L9) loads it over any shell variables, and [llm.py:17](backend/app/llm.py#L17) refuses to start without keys, rather than letting boto3 fall back to `~/.aws`.
- **The model is built once** at [llm.py:19](backend/app/llm.py#L19) and shared by every agent. No `temperature` is set: the newest Claude models reject sampling parameters.
- **Versions** are pinned in [backend/requirements.txt](backend/requirements.txt): deepagents 0.7.41, langgraph 1.2.24, langchain 1.5.2, langchain-aws 1.10.0, langfuse 5.2.0, Flask 3.1.3. Langfuse's SDK is on major version 5: its LangChain `CallbackHandler` and `propagate_attributes` are what this code uses, and it still reads `LANGFUSE_HOST` (its newer name is `LANGFUSE_BASE_URL`).
- **Notes** live in a module-level list ([notes_tools.py:3](backend/app/tools/notes_tools.py#L3)): shared by every chat and mode, gone on restart.

```
backend/app/
  api.py                 Flask POST /chat
  llm.py                 the Bedrock chat model
  specialists.py         the three sub-agents, shared by both orchestrators
  react_agent.py         pattern 1
  deep_orchestrator.py   pattern 2
  graph_orchestrator.py  pattern 3
  path_recorder.py       callback → the UI's path panel
  tracing.py             Langfuse trace per message
  tools/                 time, math, notes
backend/tests/           fake_model.py + tests for tools, patterns, API
frontend/src/App.jsx     the whole UI
scripts/                 smoke, list_models, draw_graphs
```
