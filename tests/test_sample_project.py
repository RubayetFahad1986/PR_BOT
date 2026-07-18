"""Tests for the target repo's code, including the Step 8 refactor guarantee."""

import pytest

from sample_project import calculator
from sample_project.legacy_report import make_report
from sample_project.report import build_report

ROWS = [
    {"name": "widget", "qty": 3, "price": 19.99},
    {"name": "gadget", "qty": 10, "price": 120.00},
]


def test_add():
    assert calculator.add(2, 3) == 5


def test_divide_by_zero_raises():
    with pytest.raises(ZeroDivisionError):
        calculator.divide(1, 0)


def test_average_empty_raises():
    with pytest.raises(ValueError):
        calculator.average([])


def test_report_totals():
    result = build_report(ROWS)
    assert result["subtotal"] == 1259.97
    assert result["discount"] == 126.0


def test_refactor_matches_legacy_behavior():
    """Step 8: the refactored report must behave exactly like the legacy one."""
    for rows in ([], ROWS, [{"name": "a", "qty": 1, "price": 5}]):
        assert build_report(rows) == make_report(rows)
