from __future__ import annotations

import pytest

from localkeep.retrieval.dates import month_bounds, parse_iso_date, parse_month_year


def test_month_bounds_june_2024():
    start, end = month_bounds(2024, 6)
    assert start == "2024-06-01"
    assert end == "2024-06-30"


def test_month_bounds_february_leap_and_non_leap():
    assert month_bounds(2024, 2) == ("2024-02-01", "2024-02-29")
    assert month_bounds(2023, 2) == ("2023-02-01", "2023-02-28")


def test_month_bounds_invalid_month():
    with pytest.raises(ValueError, match="Invalid month"):
        month_bounds(2024, 0)
    with pytest.raises(ValueError, match="Invalid month"):
        month_bounds(2024, 13)


def test_parse_month_year_case_insensitive():
    assert parse_month_year("June 2024") == ("2024-06-01", "2024-06-30")
    assert parse_month_year("june 2024") == ("2024-06-01", "2024-06-30")
    assert parse_month_year("JUNE 2024") == ("2024-06-01", "2024-06-30")


def test_parse_month_year_invalid():
    with pytest.raises(ValueError):
        parse_month_year("Not a date")
    with pytest.raises(ValueError):
        parse_month_year("Jun 2024")
    with pytest.raises(ValueError):
        parse_month_year("06 2024")


def test_parse_iso_date_happy_and_whitespace():
    assert parse_iso_date("2024-06-15") == "2024-06-15"
    assert parse_iso_date(" 2024-06-15 ") == "2024-06-15"


@pytest.mark.parametrize(
    "bad",
    [
        "nope",
        "2024-6-15",
        "2024/06/15",
        "2024-06-15T12:00:00",
        "",
        "   ",
        "2024-13-01",
        "2024-02-30",
    ],
)
def test_parse_iso_date_rejects_invalid(bad: str):
    with pytest.raises(ValueError):
        parse_iso_date(bad)
