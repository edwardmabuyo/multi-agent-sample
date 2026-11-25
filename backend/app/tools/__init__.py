"""The tools, grouped the way the specialist agents use them."""

from app.tools.math_tools import add, evaluate, multiply
from app.tools.notes_tools import list_notes, save_note
from app.tools.time_tools import current_date, current_time, days_until

TIME_TOOLS = [current_date, current_time, days_until]
MATH_TOOLS = [add, multiply, evaluate]
NOTES_TOOLS = [save_note, list_notes]
ALL_TOOLS = TIME_TOOLS + MATH_TOOLS + NOTES_TOOLS
