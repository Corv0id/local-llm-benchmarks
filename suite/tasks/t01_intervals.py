"""Pilot task t1-bugfix."""

CATEGORY = 'bugfix'

PROMPT = (
    'The tests in test_intervals.py fail. Fix the bugs in intervals.py so that all tests pass. '
    'Do not edit test files. Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'intervals.py': r'''
def merge_intervals(intervals):
    """Merge overlapping or touching [start, end] intervals; return them sorted by start."""
    result = []
    for start, end in intervals:
        if result and start < result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result
''',
    'test_intervals.py': r'''
import unittest
from intervals import merge_intervals

class T(unittest.TestCase):
    def test_overlap(self):
        self.assertEqual(merge_intervals([[1, 3], [2, 6], [8, 10]]), [[1, 6], [8, 10]])
    def test_touching(self):
        self.assertEqual(merge_intervals([[1, 4], [4, 5]]), [[1, 5]])
    def test_unsorted(self):
        self.assertEqual(merge_intervals([[8, 10], [1, 3], [2, 6]]), [[1, 6], [8, 10]])
    def test_empty(self):
        self.assertEqual(merge_intervals([]), [])
    def test_input_not_mutated(self):
        data = [[1, 3], [2, 4]]
        merge_intervals(data)
        self.assertEqual(data, [[1, 3], [2, 4]])

if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'intervals.py': r'''
def merge_intervals(intervals):
    """Merge overlapping or touching [start, end] intervals; return them sorted by start."""
    result = []
    for start, end in sorted(intervals):
        if result and start <= result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result
''',
}
