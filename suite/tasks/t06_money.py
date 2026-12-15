"""Bugfix task: money formatting and parsing."""

CATEGORY = 'bugfix'

PROMPT = (
    'Money formatting and parsing are broken: test_money.py fails. Fix money.py so that all tests pass. '
    'Do not edit test files. Run `python3 -m unittest -v` to confirm.'
)

FILES = {
    'money.py': r'''
SYMBOLS = {"USD": "$", "EUR": "\u20ac", "GBP": "\u00a3"}

def format_money(cents, currency="USD"):
    """Format an integer number of cents as e.g. '$1,234.56'."""
    symbol = SYMBOLS.get(currency, currency)
    return "{}{:,.2f}".format(symbol, cents / 100)


def parse_money(text):
    """Parse a string like '$1,234.56' and return an integer number of cents."""
    negative = text.strip().startswith("-")
    x = text.strip().lstrip("-").replace(",", "").lstrip("$\u20ac\u00a3")
    value = int(float(x) * 100)
    return -value if negative else value
''',
    'test_money.py': r'''
import unittest
from money import format_money, parse_money

class T(unittest.TestCase):
    def test_format_grouped(self):
        self.assertEqual(format_money(123456), "$1,234.56")
    def test_format_cents(self):
        self.assertEqual(format_money(5), "$0.05")
    def test_format_negative(self):
        self.assertEqual(format_money(-1999), "-$19.99")
    def test_format_eur(self):
        self.assertEqual(format_money(1200, "EUR"), "\u20ac12.00")
    def test_format_unknown_currency(self):
        with self.assertRaises(ValueError):
            format_money(100, "XYZ")
    def test_parse_grouped(self):
        self.assertEqual(parse_money("$1,234.56"), 123456)
    def test_parse_rounding(self):
        self.assertEqual(parse_money("$0.29"), 29)
    def test_parse_negative(self):
        self.assertEqual(parse_money("-$19.99"), -1999)

if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'money.py': r'''
from decimal import Decimal

SYMBOLS = {"USD": "$", "EUR": "\u20ac", "GBP": "\u00a3"}

def format_money(cents, currency="USD"):
    """Format an integer number of cents as e.g. '$1,234.56'."""
    if currency not in SYMBOLS:
        raise ValueError("unknown currency: %s" % currency)
    symbol = SYMBOLS[currency]
    sign = "-" if cents < 0 else ""
    amount = abs(cents)
    return "{}{}{:,.2f}".format(sign, symbol, amount / 100)


def parse_money(text):
    """Parse a string like '$1,234.56' and return an integer number of cents."""
    value = int(Decimal(text.strip().replace(",", "").lstrip("-").lstrip("$\u20ac\u00a3")) * 100)
    return -value if text.strip().startswith("-") else value
''',
}