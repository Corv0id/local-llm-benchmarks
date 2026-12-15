"""Multifile task: order pricing across models, discounts and tax with exact decimal rules."""

CATEGORY = 'multifile'

PROMPT = (
    'Make all tests in test_pricing.py pass. Implement the pricing pipeline across models.py,'
    ' discounts.py, tax.py and pricing.py. Rules: a LineItem with qty < 1 or unit_cents < 0 '
    'raises ValueError from __post_init__. Subtotal is the sum of unit_cents*qty. Coupons: None '
    'gives 0; "PCT10" gives 10% of subtotal rounded half-up to the cent; "FLAT500" gives 500; '
    'the discount never exceeds the subtotal; any other coupon raises ValueError. Tax is '
    'computed on (subtotal - discount) at the region rate from TAX_RATES using Decimal with '
    'ROUND_HALF_UP to whole cents; an unknown region raises ValueError. price(order) returns '
    '{"subtotal", "discount", "tax", "total"} as ints where total = subtotal - discount + tax. '
    'Do not edit test files. Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'models.py': r'''
from dataclasses import dataclass


@dataclass
class LineItem:
    sku: str
    unit_cents: int
    qty: int


@dataclass
class Order:
    items: list
    region: str
    coupon: str = None
''',
    'discounts.py': r'''
def discount_for(subtotal: int, coupon):
    raise NotImplementedError
''',
    'tax.py': r'''
TAX_RATES = {"CA": "0.0725", "NY": "0.04", "OR": "0"}


def tax_for(amount_cents: int, region: str) -> int:
    raise NotImplementedError
''',
    'pricing.py': r'''
from discounts import discount_for
from tax import tax_for


def price(order) -> dict:
    raise NotImplementedError
''',
    'test_pricing.py': r'''
import unittest
from models import LineItem, Order
from pricing import price


class T(unittest.TestCase):
    def test_ca_pct10_with_rounding(self):
        order = Order([LineItem("x", 1995, 1)], region="CA", coupon="PCT10")
        result = price(order)
        self.assertEqual(result["subtotal"], 1995)
        self.assertEqual(result["discount"], 200)  # 199.5 rounds half-up to 200
        self.assertEqual(result["tax"], 130)  # 1795 * 0.0725 = 130.1375 -> 130
        self.assertEqual(result["total"], 1925)

    def test_flat500_capped_at_subtotal(self):
        order = Order([LineItem("y", 300, 1)], region="CA", coupon="FLAT500")
        result = price(order)
        self.assertEqual(result["discount"], 300)
        self.assertEqual(result["tax"], 0)
        self.assertEqual(result["total"], 0)

    def test_or_order_has_zero_tax(self):
        order = Order([LineItem("z", 1000, 2)], region="OR")
        result = price(order)
        self.assertEqual(result["subtotal"], 2000)
        self.assertEqual(result["discount"], 0)
        self.assertEqual(result["tax"], 0)
        self.assertEqual(result["total"], 2000)

    def test_unknown_coupon_raises(self):
        order = Order([LineItem("x", 100, 1)], region="CA", coupon="NOPE")
        with self.assertRaises(ValueError):
            price(order)

    def test_unknown_region_raises(self):
        order = Order([LineItem("x", 100, 1)], region="TX")
        with self.assertRaises(ValueError):
            price(order)

    def test_bad_line_item_raises(self):
        with self.assertRaises(ValueError):
            LineItem("x", 100, 0)
        with self.assertRaises(ValueError):
            LineItem("x", -1, 2)


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'models.py': r'''
from dataclasses import dataclass


@dataclass
class LineItem:
    sku: str
    unit_cents: int
    qty: int

    def __post_init__(self):
        if self.qty < 1:
            raise ValueError("qty must be at least 1")
        if self.unit_cents < 0:
            raise ValueError("unit_cents must be >= 0")


@dataclass
class Order:
    items: list
    region: str
    coupon: str = None
''',
    'discounts.py': r'''
from decimal import Decimal, ROUND_HALF_UP


def discount_for(subtotal: int, coupon) -> int:
    if coupon is None:
        return 0
    if coupon == "PCT10":
        raw = Decimal(subtotal) * Decimal("0.10")
        discount = int(raw.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    elif coupon == "FLAT500":
        discount = 500
    else:
        raise ValueError(f"unknown coupon: {coupon}")
    return min(discount, subtotal)
''',
    'tax.py': r'''
from decimal import Decimal, ROUND_HALF_UP

TAX_RATES = {"CA": "0.0725", "NY": "0.04", "OR": "0"}


def tax_for(amount_cents: int, region: str) -> int:
    if region not in TAX_RATES:
        raise ValueError(f"unknown region: {region}")
    rate = Decimal(TAX_RATES[region])
    raw = Decimal(amount_cents) * rate
    return int(raw.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
''',
    'pricing.py': r'''
from discounts import discount_for
from tax import tax_for


def price(order) -> dict:
    subtotal = sum(item.unit_cents * item.qty for item in order.items)
    discount = discount_for(subtotal, order.coupon)
    tax = tax_for(subtotal - discount, order.region)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "tax": tax,
        "total": subtotal - discount + tax,
    }
''',
}