"""Pilot task t3-multifile."""

CATEGORY = 'multifile'

PROMPT = (
    'Make all tests in test_store.py pass. Store.add and Store.remove must raise ValueError for'
    ' qty <= 0; remove must raise ValueError (leaving qty unchanged) when removing more than is'
    ' in stock, and KeyError for unknown skus. Add Item.is_low(threshold) in models.py (qty <= '
    'threshold) and Store.low_stock(threshold) returning low items sorted by sku. Do not edit '
    'test files. Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'models.py': r'''
from dataclasses import dataclass

@dataclass
class Item:
    sku: str
    name: str
    qty: int = 0
''',
    'store.py': r'''
from models import Item

class Store:
    def __init__(self):
        self._items: dict[str, Item] = {}

    def add(self, sku: str, name: str, qty: int) -> None:
        if sku in self._items:
            self._items[sku].qty += qty
        else:
            self._items[sku] = Item(sku, name, qty)

    def remove(self, sku: str, qty: int) -> None:
        self._items[sku].qty -= qty

    def get(self, sku: str) -> Item:
        return self._items[sku]
''',
    'test_store.py': r'''
import unittest
from store import Store

class T(unittest.TestCase):
    def setUp(self):
        self.s = Store()
        self.s.add("a1", "apple", 10)
        self.s.add("b2", "banana", 2)
        self.s.add("c3", "cherry", 1)

    def test_remove_ok(self):
        self.s.remove("a1", 4)
        self.assertEqual(self.s.get("a1").qty, 6)

    def test_remove_too_many_raises_and_keeps_qty(self):
        with self.assertRaises(ValueError):
            self.s.remove("b2", 3)
        self.assertEqual(self.s.get("b2").qty, 2)

    def test_remove_unknown_sku_raises_keyerror(self):
        with self.assertRaises(KeyError):
            self.s.remove("zz", 1)

    def test_non_positive_qty_raises(self):
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                self.s.add("a1", "apple", bad)
            with self.assertRaises(ValueError):
                self.s.remove("a1", bad)

    def test_low_stock_sorted_by_sku(self):
        self.assertEqual([i.sku for i in self.s.low_stock(2)], ["b2", "c3"])

    def test_item_is_low(self):
        self.assertTrue(self.s.get("b2").is_low(2))
        self.assertFalse(self.s.get("a1").is_low(2))

if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'models.py': r'''
from dataclasses import dataclass


@dataclass
class Item:
    sku: str
    name: str
    qty: int = 0

    def is_low(self, threshold: int) -> bool:
        return self.qty <= threshold
''',
    'store.py': r'''
from models import Item


class Store:
    def __init__(self):
        self._items: dict[str, Item] = {}

    def add(self, sku: str, name: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("qty must be positive")
        if sku in self._items:
            self._items[sku].qty += qty
        else:
            self._items[sku] = Item(sku, name, qty)

    def remove(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("qty must be positive")
        item = self._items[sku]
        if qty > item.qty:
            raise ValueError("not enough stock")
        item.qty -= qty

    def get(self, sku: str) -> Item:
        return self._items[sku]

    def low_stock(self, threshold: int) -> list[Item]:
        return sorted((i for i in self._items.values() if i.is_low(threshold)), key=lambda i: i.sku)
''',
}
