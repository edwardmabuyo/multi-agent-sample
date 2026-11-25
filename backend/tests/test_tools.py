"""Plain unit tests: the tools are ordinary functions, so call them directly."""

from datetime import date, timedelta

import pytest

from app.tools import math_tools, notes_tools, time_tools


def test_current_date_is_today():
    assert time_tools.current_date().startswith(date.today().isoformat())


def test_current_time_in_a_timezone():
    assert time_tools.current_time("Asia/Manila").endswith(" in Asia/Manila")


def test_current_time_rejects_unknown_timezone():
    assert "Unknown timezone" in time_tools.current_time("Mars/Olympus")


def test_days_until_counts_forward_and_back():
    assert time_tools.days_until((date.today() + timedelta(days=10)).isoformat()) == "10 days"
    assert time_tools.days_until((date.today() - timedelta(days=3)).isoformat()) == "-3 days"


def test_days_until_rejects_bad_dates():
    assert "not a date" in time_tools.days_until("next friday")


def test_add_and_multiply():
    assert math_tools.add(2, 3) == 5
    assert math_tools.multiply(4, 2.5) == 10


@pytest.mark.parametrize(
    ("expression", "expected"),
    [("2 + 3 * 4", "14"), ("(2 + 3) * 4 / 5", "4.0"), ("-2 ** 2", "-4"), ("17 % 5", "2")],
)
def test_evaluate_arithmetic(expression, expected):
    assert math_tools.evaluate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    ["__import__('os').system('ls')", "open('x')", "2 ** 1000", "1 / 0", "2 +"],
)
def test_evaluate_refuses_anything_but_arithmetic(expression):
    assert math_tools.evaluate(expression).startswith("Cannot evaluate")


def test_notes_are_saved_and_listed(monkeypatch):
    monkeypatch.setattr(notes_tools, "NOTES", [])
    assert notes_tools.list_notes() == "No notes yet."
    assert notes_tools.save_note("buy milk") == "Saved note #1."
    notes_tools.save_note("call mum")
    assert notes_tools.list_notes() == "1. buy milk\n2. call mum"
