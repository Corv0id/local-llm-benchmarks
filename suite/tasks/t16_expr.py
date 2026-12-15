"""Hard task: arithmetic expression evaluator without eval."""

CATEGORY = 'hard'

PROMPT = (
    'Implement evaluate(expr) in expr.py so that all tests in test_expr.py pass. It must support '
    'ints and decimals, + - * / **, parentheses and unary minus, with Python precedence and '
    'associativity (** is right-associative and binds tighter than unary minus on its left). '
    'Raise ValueError for malformed input; division by zero raises ZeroDivisionError. Do not use '
    'eval, exec, compile or the ast module. Do not edit test files. '
    'Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'expr.py': r'''
def evaluate(expr: str):
    """Evaluate an arithmetic expression and return an int or float."""
    raise NotImplementedError
''',
    'test_expr.py': r'''
import os
import re
import unittest
from expr import evaluate


class T(unittest.TestCase):
    def test_values(self):
        cases = {
            "1 + 2 * 3": 7,
            "(1 + 2) * 3": 9,
            "2 ** 3 ** 2": 512,
            "-2 ** 2": -4,
            "2 ** -1": 0.5,
            "10 / 4": 2.5,
            "7 - 3 - 2": 2,
            "2 * (3 + 4) - -1": 15,
            "1.5 * 2": 3.0,
            " 42 ": 42,
            "--3": 3,
            "((2))": 2,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(evaluate(text), expected)

    def test_int_stays_int(self):
        self.assertIsInstance(evaluate("7 - 3 - 2"), int)

    def test_malformed(self):
        for bad in ["", "1 +", "(1", "1)", "1 2", "2 * * 3", "abc", "1..2", "()"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    evaluate(bad)

    def test_division_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            evaluate("1 / (2 - 2)")

    def test_no_eval(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "expr.py")) as f:
            source = f.read()
        self.assertIsNone(re.search(r"(?<![\w.])(eval|exec|compile)\s*\(", source))
        self.assertIsNone(re.search(r"^\s*(import|from)\s+ast\b", source, re.M))


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'expr.py': r'''
import re

_TOKEN = re.compile(r"\s*(?:(\d+\.\d+|\d+)|(\*\*|[-+*/()]))")


def _tokenize(expr):
    tokens, pos, text = [], 0, expr.rstrip()
    while pos < len(text):
        match = _TOKEN.match(text, pos)
        if not match:
            raise ValueError(f"unexpected input at {pos}: {expr!r}")
        number, op = match.groups()
        if number is not None:
            tokens.append(("num", float(number) if "." in number else int(number)))
        else:
            tokens.append(("op", op))
        pos = match.end()
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else (None, None)

    def take_op(self, *ops):
        kind, value = self.peek()
        if kind == "op" and value in ops:
            self.i += 1
            return value
        return None

    def expr(self):
        value = self.term()
        while (op := self.take_op("+", "-")) is not None:
            rhs = self.term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def term(self):
        value = self.unary()
        while (op := self.take_op("*", "/")) is not None:
            rhs = self.unary()
            value = value * rhs if op == "*" else value / rhs
        return value

    def unary(self):
        if self.take_op("-") is not None:
            return -self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.take_op("**") is not None:
            return base ** self.unary()
        return base

    def atom(self):
        kind, value = self.peek()
        if kind == "num":
            self.i += 1
            return value
        if self.take_op("(") is not None:
            value = self.expr()
            if self.take_op(")") is None:
                raise ValueError("missing )")
            return value
        raise ValueError(f"unexpected token {value!r}")


def evaluate(expr: str):
    """Evaluate an arithmetic expression and return an int or float."""
    tokens = _tokenize(expr)
    if not tokens:
        raise ValueError("empty expression")
    parser = _Parser(tokens)
    value = parser.expr()
    if parser.i != len(tokens):
        raise ValueError(f"unexpected trailing input in {expr!r}")
    return value
''',
}
