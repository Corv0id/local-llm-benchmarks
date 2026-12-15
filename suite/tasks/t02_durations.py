"""Pilot task t2-feature."""

CATEGORY = 'feature'

PROMPT = (
    'Implement parse_duration in durations.py according to its docstring so that all tests in '
    'test_durations.py pass. Do not edit test files. Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'durations.py': r'''
def parse_duration(text: str) -> int:
    """Parse durations like "1h30m", "45s", "2h", "1h0m5s" into total seconds.

    Units are h, m, s, in that order, each at most once, each with a non-negative
    integer. Surrounding whitespace is allowed. Raise ValueError for anything else
    (empty string, unknown unit, wrong order, repeated unit, missing number).
    """
    raise NotImplementedError
''',
    'test_durations.py': r'''
import unittest
from durations import parse_duration

class T(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("45s"), 45)
        self.assertEqual(parse_duration("2h"), 7200)
        self.assertEqual(parse_duration("1h0m5s"), 3605)
        self.assertEqual(parse_duration("  10m "), 600)
    def test_invalid(self):
        for bad in ["", "5", "1d", "30m1h", "1h1h", "h", "1.5h", "-1h", "1h 30m"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_duration(bad)

if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'durations.py': r'''
import re

_PATTERN = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?")


def parse_duration(text: str) -> int:
    """Parse durations like "1h30m", "45s", "2h", "1h0m5s" into total seconds.

    Units are h, m, s, in that order, each at most once, each with a non-negative
    integer. Surrounding whitespace is allowed. Raise ValueError for anything else
    (empty string, unknown unit, wrong order, repeated unit, missing number).
    """
    match = _PATTERN.fullmatch(text.strip())
    if not match or not any(match.groups()):
        raise ValueError(f"invalid duration: {text!r}")
    h, m, s = (int(g) if g else 0 for g in match.groups())
    return h * 3600 + m * 60 + s
''',
}
