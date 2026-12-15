"""Hard task: labelled half-open interval index with coverage and gaps."""

CATEGORY = 'hard'

PROMPT = (
    'Implement IntervalIndex in intervals.py so that all tests in test_intervals.py pass. Read '
    'the class docstring carefully: intervals are half-open [start, end), labels may repeat, and '
    'coverage/gaps work on the union of all stored intervals. Do not edit test files. '
    'Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'intervals.py': r'''
class IntervalIndex:
    """Stores labelled half-open intervals [start, end) with numeric bounds.

    - add(start, end, label): start < end, else ValueError. The same label may be added
      several times.
    - overlaps(start, end): sorted list of DISTINCT labels whose interval overlaps the
      half-open query [start, end). Touching at an endpoint is not overlapping.
    - point(x): sorted list of distinct labels whose interval contains x (start <= x < end).
    - remove(label): remove every interval with that label; KeyError if there is none.
    - coverage(start, end): total length of the union of stored intervals inside [start, end).
    - gaps(start, end): list of (gap_start, gap_end) tuples, in order, for the parts of
      [start, end) not covered by any stored interval.
    - Every query with start >= end raises ValueError.
    """

    def add(self, start, end, label):
        raise NotImplementedError

    def overlaps(self, start, end):
        raise NotImplementedError

    def point(self, x):
        raise NotImplementedError

    def remove(self, label):
        raise NotImplementedError

    def coverage(self, start, end):
        raise NotImplementedError

    def gaps(self, start, end):
        raise NotImplementedError
''',
    'test_intervals.py': r'''
import unittest
from intervals import IntervalIndex


class T(unittest.TestCase):
    def setUp(self):
        self.idx = IntervalIndex()
        self.idx.add(0, 10, "a")
        self.idx.add(5, 15, "b")
        self.idx.add(20, 30, "c")

    def test_overlaps_half_open(self):
        self.assertEqual(self.idx.overlaps(10, 20), ["b"])
        self.assertEqual(self.idx.overlaps(0, 100), ["a", "b", "c"])
        self.assertEqual(self.idx.overlaps(15, 20), [])

    def test_point(self):
        self.assertEqual(self.idx.point(5), ["a", "b"])
        self.assertEqual(self.idx.point(10), ["b"])
        self.assertEqual(self.idx.point(30), [])

    def test_coverage(self):
        self.assertEqual(self.idx.coverage(0, 30), 25)
        self.assertEqual(self.idx.coverage(12, 22), 5)
        self.assertEqual(self.idx.coverage(40, 50), 0)

    def test_gaps(self):
        self.assertEqual(self.idx.gaps(0, 30), [(15, 20)])
        self.assertEqual(self.idx.gaps(-5, 35), [(-5, 0), (15, 20), (30, 35)])
        self.assertEqual(self.idx.gaps(0, 15), [])
        self.assertEqual(self.idx.gaps(16, 18), [(16, 18)])

    def test_duplicate_labels_and_remove(self):
        self.idx.add(40, 50, "a")
        self.assertEqual(self.idx.overlaps(45, 46), ["a"])
        self.assertEqual(self.idx.overlaps(0, 100), ["a", "b", "c"])
        self.idx.remove("a")
        self.assertEqual(self.idx.point(2), [])
        self.assertEqual(self.idx.point(45), [])
        self.assertEqual(self.idx.coverage(0, 30), 20)
        with self.assertRaises(KeyError):
            self.idx.remove("a")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.idx.add(5, 5, "x")
        for method in (self.idx.overlaps, self.idx.coverage, self.idx.gaps):
            with self.assertRaises(ValueError):
                method(3, 3)


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'intervals.py': r'''
class IntervalIndex:
    """Stores labelled half-open intervals [start, end) with numeric bounds."""

    def __init__(self):
        self._items = []

    @staticmethod
    def _check(start, end):
        if not start < end:
            raise ValueError("start must be < end")

    def add(self, start, end, label):
        self._check(start, end)
        self._items.append((start, end, label))

    def overlaps(self, start, end):
        self._check(start, end)
        return sorted({lab for s, e, lab in self._items if s < end and start < e})

    def point(self, x):
        return sorted({lab for s, e, lab in self._items if s <= x < e})

    def remove(self, label):
        kept = [item for item in self._items if item[2] != label]
        if len(kept) == len(self._items):
            raise KeyError(label)
        self._items = kept

    def _union(self, start, end):
        clipped = sorted(
            (max(s, start), min(e, end)) for s, e, _ in self._items if s < end and start < e
        )
        merged = []
        for s, e in clipped:
            if merged and s <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        return merged

    def coverage(self, start, end):
        self._check(start, end)
        return sum(e - s for s, e in self._union(start, end))

    def gaps(self, start, end):
        self._check(start, end)
        result, cursor = [], start
        for s, e in self._union(start, end):
            if s > cursor:
                result.append((cursor, s))
            cursor = max(cursor, e)
        if cursor < end:
            result.append((cursor, end))
        return result
''',
}
