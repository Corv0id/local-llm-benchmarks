"""Bugfix task: mutable default arguments."""

CATEGORY = 'bugfix'

PROMPT = (
    'The cache behaves incorrectly: test_lookup.py fails. Fix lookup.py so that all tests pass. '
    'Do not edit test files. Run `python3 -m unittest -v` to confirm.'
)

FILES = {
    'lookup.py': r'''
def fetch(key, compute, cache={}):
    """Return cache[key] if present, otherwise store and return compute(key)."""
    if key in cache:
        return cache[key]
    value = compute(key)
    cache[key] = value
    return value


def add_tag(tag, tags=[]):
    """Append tag to tags and return the list."""
    tags.append(tag)
    return tags
''',
    'test_lookup.py': r'''
import unittest
from lookup import fetch, add_tag

class T(unittest.TestCase):
    def test_fetch_no_shared_cache(self):
        self.assertEqual(fetch("a", lambda k: 1), 1)
        self.assertEqual(fetch("a", lambda k: 2), 2)
    def test_fetch_uses_explicit_cache(self):
        d = {}
        calls = [0]
        def compute(key):
            calls[0] += 1
            return len(calls)
        self.assertEqual(fetch("a", compute, d), 1)
        self.assertEqual(fetch("a", compute, d), 1)
        self.assertEqual(calls[0], 1)
    def test_add_tag_no_shared_default(self):
        self.assertEqual(add_tag("x"), ["x"])
        self.assertEqual(add_tag("y"), ["y"])
    def test_add_tag_explicit_list(self):
        self.assertEqual(add_tag("z", ["w"]), ["w", "z"])

if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'lookup.py': r'''
def fetch(key, compute, cache=None):
    """Return cache[key] if present, otherwise store and return compute(key)."""
    if cache is None:
        cache = {}
    if key in cache:
        return cache[key]
    value = compute(key)
    cache[key] = value
    return value


def add_tag(tag, tags=None):
    """Append tag to tags and return the list."""
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
''',
}