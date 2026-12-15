"""Refactor task: replace stringly-typed order status with an Enum across two files."""

CATEGORY = 'refactor'

PROMPT = (
    'Refactor orders.py and workflow.py to replace the stringly-typed order status with an '
    'Enum, without changing behaviour for valid flows. Add class Status(str, Enum) in orders.py '
    'with NEW="new", PAID="paid", SHIPPED="shipped" and CANCELLED="cancelled"; Order.status '
    'defaults to Status.NEW. workflow.py must use Status everywhere, with ALLOWED keyed by '
    'Status members. transition must accept a Status or its string value, coerce with '
    'Status(value) (so unknown values raise ValueError), and always store a Status on the '
    'order. Make all tests in test_workflow.py pass. Do not edit test files. Run'
    ' `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'orders.py': r'''
from dataclasses import dataclass


@dataclass
class Order:
    id: int
    status: str = "new"
''',
    'workflow.py': r'''
from orders import Order

ALLOWED = {"new": {"paid", "cancelled"}, "paid": {"shipped", "cancelled"}}


def transition(order: Order, new_status: str) -> None:
    if new_status not in ALLOWED.get(order.status, set()):
        raise ValueError(f"cannot go from {order.status} to {new_status}")
    order.status = new_status
''',
    'test_workflow.py': r'''
import unittest
from enum import Enum

from orders import Order, Status
from workflow import ALLOWED, transition


class T(unittest.TestCase):
    def test_default_status_is_new_member(self):
        self.assertIsInstance(Status, type)
        self.assertTrue(issubclass(Status, Enum))
        self.assertIs(Order(1).status, Status.NEW)

    def test_transition_stores_status_member(self):
        o = Order(1)
        transition(o, "paid")
        self.assertIs(o.status, Status.PAID)

    def test_transition_accepts_enum(self):
        o = Order(1)
        transition(o, Status.CANCELLED)
        self.assertIs(o.status, Status.CANCELLED)

    def test_status_equals_its_string_value(self):
        self.assertEqual(Status.PAID, "paid")

    def test_invalid_transitions_raise(self):
        o = Order(1)
        with self.assertRaises(ValueError):
            transition(o, "shipped")  # new -> shipped is not allowed
        transition(o, "paid")
        transition(o, "shipped")  # paid -> shipped is allowed
        with self.assertRaises(ValueError):
            transition(o, "paid")  # shipped -> paid is not allowed

    def test_unknown_value_raises(self):
        o = Order(1)
        with self.assertRaises(ValueError):
            transition(o, "lost")

    def test_allowed_keys_are_status_members(self):
        self.assertTrue(len(ALLOWED) > 0)
        for key in ALLOWED:
            self.assertIsInstance(key, Status)


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'orders.py': r'''
from dataclasses import dataclass
from enum import Enum


class Status(str, Enum):
    NEW = "new"
    PAID = "paid"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


@dataclass
class Order:
    id: int
    status: Status = Status.NEW
''',
    'workflow.py': r'''
from orders import Order, Status

ALLOWED = {
    Status.NEW: {Status.PAID, Status.CANCELLED},
    Status.PAID: {Status.SHIPPED, Status.CANCELLED},
}


def transition(order: Order, new_status) -> None:
    status = Status(new_status)  # coerces strings; raises ValueError for unknown values
    if status not in ALLOWED.get(Status(order.status), set()):
        raise ValueError(f"cannot go from {order.status} to {status}")
    order.status = status
''',
}