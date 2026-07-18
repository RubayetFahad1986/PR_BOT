"""Sales report generation — REFACTORED version of legacy_report.py (Step 8).

Behavior is identical to the legacy module; tests in
tests/test_sample_project.py prove both give the same output.
"""

from dataclasses import dataclass


@dataclass
class LineItem:
    name: str
    quantity: int
    unit_price: float

    @property
    def total(self) -> float:
        return self.quantity * self.unit_price


TAX_RATE = 0.15
DISCOUNT_THRESHOLD = 1000.0
DISCOUNT_RATE = 0.10


def _parse_items(rows: list[dict]) -> list[LineItem]:
    return [
        LineItem(row["name"], int(row["qty"]), float(row["price"]))
        for row in rows
    ]


def _subtotal(items: list[LineItem]) -> float:
    return sum(item.total for item in items)


def build_report(rows: list[dict]) -> dict:
    """Compute subtotal, discount, tax and grand total for a sale."""
    items = _parse_items(rows)
    subtotal = _subtotal(items)
    discount = subtotal * DISCOUNT_RATE if subtotal > DISCOUNT_THRESHOLD else 0.0
    taxed_base = subtotal - discount
    tax = taxed_base * TAX_RATE
    return {
        "subtotal": round(subtotal, 2),
        "discount": round(discount, 2),
        "tax": round(tax, 2),
        "total": round(taxed_base + tax, 2),
    }
