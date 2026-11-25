import pytest

from app.tools import notes_tools


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Tests never trace to Langfuse, even when the root .env has keys, and start with no notes."""
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.setattr(notes_tools, "NOTES", [])
