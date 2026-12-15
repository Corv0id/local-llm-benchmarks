"""Bugfix task: pagination helpers."""

CATEGORY = 'bugfix'

PROMPT = (
    'Pagination is broken: test_paginate.py fails. Fix paginate.py so that all tests pass. '
    'Do not edit test files. Run `python3 -m unittest -v` to confirm.'
)

FILES = {
    'paginate.py': r'''
def paginate(items, page, per_page):
    """Return the requested 1-based page's slice of items."""
    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be >= 1")
    start = page * per_page
    return items[start:start + per_page]


def total_pages(n, per_page):
    """Return the number of pages needed for n items given per_page per page."""
    return n // per_page
''',
    'test_paginate.py': r'''
import unittest
from paginate import paginate, total_pages

class T(unittest.TestCase):
    def test_first_page(self):
        self.assertEqual(paginate(list(range(10)), 1, 3), [0, 1, 2])
    def test_last_page(self):
        self.assertEqual(paginate(list(range(10)), 4, 3), [9])
    def test_empty_page(self):
        self.assertEqual(paginate(list(range(10)), 5, 3), [])
    def test_bad_page(self):
        with self.assertRaises(ValueError):
            paginate(list(range(10)), 0, 3)
    def test_bad_per_page(self):
        with self.assertRaises(ValueError):
            paginate(list(range(10)), 1, 0)
    def test_total_pages_exact(self):
        self.assertEqual(total_pages(9, 3), 3)
    def test_total_pages_partial(self):
        self.assertEqual(total_pages(10, 3), 4)
    def test_total_pages_empty(self):
        self.assertEqual(total_pages(0, 3), 0)

if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'paginate.py': r'''
def paginate(items, page, per_page):
    """Return the requested 1-based page's slice of items."""
    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be >= 1")
    start = (page - 1) * per_page
    return items[start:start + per_page]


def total_pages(n, per_page):
    """Return the number of pages needed for n items given per_page per page."""
    return -(-n // per_page)
''',
}