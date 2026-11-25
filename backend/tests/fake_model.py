"""A scripted chat model for tests: no AWS, no network."""

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class FakeChatModel(GenericFakeChatModel):
    """Replays the AIMessages it is given, one per model call, in order.

    bind_tools returns the model unchanged because the scripted messages already
    carry their tool calls; with_structured_output parses the next message's text
    as the requested schema, which is how a test drives the router's decision."""

    def bind_tools(self, tools, **kwargs):
        return self

    def with_structured_output(self, schema, **kwargs):
        return self | (lambda message: schema.model_validate_json(message.text))


def scripted(*messages: AIMessage) -> FakeChatModel:
    return FakeChatModel(messages=iter(messages))


def calls(tool: str, call_id: str = "call_1", **args) -> AIMessage:
    """A model turn that asks for one tool call."""
    return AIMessage("", tool_calls=[{"name": tool, "args": args, "id": call_id}])
