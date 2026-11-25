"""The three specialist agents both orchestrators route between.

Each entry has the shape Deep Agents expects for a sub-agent: a name, a description,
a system prompt and its own tools. Both orchestrators read the same descriptions, so
the only difference between them is how the choice is made."""

from app.tools import MATH_TOOLS, NOTES_TOOLS, TIME_TOOLS

SPECIALISTS = [
    {
        "name": "time_agent",
        "description": "Knows today's date, the current time in any timezone, and how many days remain until a date.",
        "system_prompt": "You answer questions about dates and times. Always use your tools; never guess the date or time.",
        "tools": TIME_TOOLS,
    },
    {
        "name": "math_agent",
        "description": "Does arithmetic: adds, multiplies and evaluates expressions such as (2 + 3) * 4.",
        "system_prompt": "You do arithmetic. Always use your tools for the calculation, then state the result.",
        "tools": MATH_TOOLS,
    },
    {
        "name": "notes_agent",
        "description": "Saves short notes and lists the notes saved so far.",
        "system_prompt": "You keep the user's notes. Save what they ask you to remember; list notes when asked.",
        "tools": NOTES_TOOLS,
    },
]

SPECIALIST_NAMES = [specialist["name"] for specialist in SPECIALISTS]
