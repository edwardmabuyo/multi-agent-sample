"""Langfuse tracing, on only when both Langfuse keys are set in .env.

One chat message becomes one Langfuse trace. This module opens the root span; the
LangChain callback handler then adds, underneath it, a span for every agent and graph
node, a span for every tool call and a generation for every model call."""

import os
from contextlib import contextmanager
from dataclasses import dataclass, field

from langfuse import get_client, propagate_attributes
from langfuse.langchain import CallbackHandler


@dataclass
class Trace:
    callbacks: list = field(default_factory=list)  # hand these to the agent run
    output: str | None = None  # set to the reply before the block ends
    url: str | None = None  # the trace link, filled in as the block ends


def enabled() -> bool:
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


@contextmanager
def trace(name: str, *, message: str, session_id: str, user_id: str):
    """Open one Langfuse trace for one chat message. Does nothing when tracing is off."""
    current = Trace()
    if not enabled():
        yield current
        return
    langfuse = get_client()  # reads LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST
    with langfuse.start_as_current_observation(as_type="span", name=name, input=message) as root:
        with propagate_attributes(session_id=session_id, user_id=user_id, trace_name=name):
            current.callbacks.append(CallbackHandler())
            yield current
            root.update(output=current.output)
            try:
                current.url = langfuse.get_trace_url()  # asks Langfuse for the project id once
            except Exception:  # a wrong key or host should cost the link, not the reply
                current.url = None
    langfuse.flush()
