"""Time tools. Each tool is a plain function: its name, type hints and docstring
become the schema the model sees. Errors come back as text so the model can recover."""

from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def current_date() -> str:
    """Return today's date as YYYY-MM-DD, with the weekday."""
    today = date.today()
    return f"{today.isoformat()} ({today:%A})"


def current_time(timezone: str = "UTC") -> str:
    """Return the current 24-hour time in an IANA timezone such as 'Europe/London'."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except (ZoneInfoNotFoundError, ValueError):
        return f"Unknown timezone '{timezone}'. Use an IANA name such as 'Asia/Manila'."
    return f"{now:%H:%M} in {timezone}"


def days_until(target_date: str) -> str:
    """Return how many days from today until target_date (YYYY-MM-DD); negative if it has passed."""
    try:
        days = (date.fromisoformat(target_date) - date.today()).days
    except ValueError:
        return f"'{target_date}' is not a date in the form YYYY-MM-DD."
    return f"{days} days"
