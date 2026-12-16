"""Indonesian display formatting shared by charts and captions."""
from datetime import date

MONTHS = ["Jan", "Feb", "Mar"]


def number(value, decimals=0):
    if value is None:
        return "—"
    return f"{value:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def short_date(value: date) -> str:
    return f"{value.day} {MONTHS[value.month - 1]}"
