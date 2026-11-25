import { useState } from "react";

const MODES = [
  { id: "react", label: "ReAct agent", hint: "one agent holds every tool" },
  { id: "deep", label: "Deep Agents orchestrator", hint: "the model picks a sub-agent through the task tool" },
  { id: "graph", label: "LangGraph supervisor", hint: "a router node picks the agent with structured output" },
];
const SESSION_ID = crypto.randomUUID(); // one conversation per page load; Langfuse groups traces by it

export default function App() {
  const [mode, setMode] = useState("graph");
  const [messages, setMessages] = useState([]); // {role, text, mode?, path?, traceUrl?, failed?}
  const [selected, setSelected] = useState(null); // index of the reply shown in the path panel
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(event) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || busy) return;
    setDraft("");
    setBusy(true);
    setSelected(null);
    setMessages((all) => [...all, { role: "user", text }]);
    const reply = await askApi(text, mode);
    setMessages((all) => [...all, { role: "assistant", mode, ...reply }]);
    setBusy(false);
  }

  const lastReply = messages.findLastIndex((message) => message.role === "assistant");
  const shown = messages[selected ?? lastReply];

  return (
    <div className="page">
      <header>
        <h1>Multi-agent chat</h1>
        <div className="modes" role="radiogroup" aria-label="Pattern">
          {MODES.map((option) => (
            <label key={option.id} className={option.id === mode ? "mode active" : "mode"} title={option.hint}>
              <input type="radio" name="mode" value={option.id} checked={option.id === mode} onChange={() => setMode(option.id)} />
              {option.label}
            </label>
          ))}
        </div>
        <p className="hint">{MODES.find((option) => option.id === mode).hint}. Each message is handled on its own: there is no chat memory.</p>
      </header>

      <main className="chat">
        <ol className="messages">
          {messages.map((message, index) => (
            <li
              key={index}
              className={`message ${message.role}${message.failed ? " failed" : ""}${shown === message ? " shown" : ""}`}
              onClick={() => message.role === "assistant" && setSelected(index)}
            >
              {message.mode && <span className="badge">{message.mode}</span>}
              {message.text}
            </li>
          ))}
          {busy && <li className="message assistant pending">Thinking…</li>}
        </ol>
        <form onSubmit={send}>
          <input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Try: What is (12 + 30) * 2?" autoFocus />
          <button disabled={busy || !draft.trim()}>Send</button>
        </form>
      </main>

      <aside className="path">
        <h2>Path</h2>
        {shown ? <PathSteps reply={shown} /> : <p className="hint">Send a message to see which agents and tools handled it.</p>}
      </aside>
    </div>
  );
}

async function askApi(message, mode) {
  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, mode, session_id: SESSION_ID }),
    });
    const body = await response.json();
    return { text: body.reply ?? body.error, failed: !response.ok, path: body.path ?? [], traceUrl: body.trace_url };
  } catch {
    return { text: "No answer from the API. Is the backend running (make backend)?", failed: true, path: [] };
  }
}

function PathSteps({ reply }) {
  return (
    <>
      <ol className="steps">
        {reply.path.map((step, index) => (
          <li key={index} className={step.tool ? "step tool" : "step agent"}>
            <div className="step-title">
              <strong>{step.agent}</strong> {step.tool ? <>called <code>{step.tool}</code></> : "ran"}
            </div>
            <Value label="in" value={step.input} />
            <Value label="out" value={step.output} />
          </li>
        ))}
      </ol>
      {reply.traceUrl ? (
        <a href={reply.traceUrl} target="_blank" rel="noreferrer">Open the trace in Langfuse</a>
      ) : (
        <p className="hint">No trace link: Langfuse keys are not set.</p>
      )}
    </>
  );
}

function Value({ label, value }) {
  const text = typeof value === "string" ? value : JSON.stringify(value, null, 1);
  return (
    <div className="value">
      <span>{label}</span>
      <pre>{text ?? "…"}</pre>
    </div>
  );
}
