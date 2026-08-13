from __future__ import annotations

import calendar
import re
from datetime import date

_MONTH_NAMES = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

_MONTH_YEAR_RE = re.compile(
    r"^(?P<month>[a-zA-Z]+)\s+(?P<year>\d{4})$",
    re.IGNORECASE,
)


def month_bounds(year: int, month: int) -> tuple[str, str]:
    if month < 1 or month > 12:
        raise ValueError(f"Invalid month: {month}")
    last_day = calendar.monthrange(year, month)[1]
    return (
        date(year, month, 1).isoformat(),
        date(year, month, last_day).isoformat(),
    )


def parse_month_year(text: str) -> tuple[str, str]:
    match = _MONTH_YEAR_RE.match(text.strip())
    if not match:
        raise ValueError(f"Expected 'Month YYYY', got: {text!r}")
    month_name = match.group("month").lower()
    year = int(match.group("year"))
    month = _MONTH_NAMES.get(month_name)
    if month is None:
        raise ValueError(f"Unknown month: {match.group('month')!r}")
    return month_bounds(year, month)


def parse_iso_date(text: str) -> str:
    """Validate and normalize YYYY-MM-DD."""
    return date.fromisoformat(text.strip()).isoformat()
