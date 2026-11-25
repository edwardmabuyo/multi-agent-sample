"""Notes tools. Notes live in a module-level list: shared by every chat, gone on restart."""

NOTES: list[str] = []


def save_note(text: str) -> str:
    """Save a short note for later."""
    NOTES.append(text)
    return f"Saved note #{len(NOTES)}."


def list_notes() -> str:
    """List every saved note, oldest first."""
    if not NOTES:
        return "No notes yet."
    return "\n".join(f"{number}. {note}" for number, note in enumerate(NOTES, start=1))
