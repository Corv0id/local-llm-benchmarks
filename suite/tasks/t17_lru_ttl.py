"""Hard task: LRU cache with per-entry TTL and an injected clock."""

CATEGORY = 'hard'

PROMPT = (
    'Implement LRUTTLCache in cache.py so that all tests in test_cache.py pass. Read the class '
    'docstring for the exact semantics (capacity eviction, TTL expiry, what refreshes recency and '
    'what refreshes the TTL, how expired entries count). Do not edit test files. '
    'Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'cache.py': r'''
import time


class LRUTTLCache:
    """A least-recently-used cache whose entries also expire after `ttl` seconds.

    - capacity < 1 or ttl <= 0 raises ValueError.
    - An entry put at time t expires at t + ttl: at that instant and later it is gone.
    - get(key, default=None) returns the value or default. A hit makes the entry most
      recently used but does NOT extend its TTL.
    - put(key, value) inserts or overwrites. Overwriting resets the TTL and makes the entry
      most recently used.
    - Expired entries never count towards capacity: before evicting for capacity, drop all
      expired entries; only then evict the least recently used live entry if still full.
    - len(cache) is the number of live (non-expired) entries.
    - `clock` is a zero-argument function returning the current time in seconds.
    """

    def __init__(self, capacity: int, ttl: float, clock=time.monotonic):
        raise NotImplementedError

    def get(self, key, default=None):
        raise NotImplementedError

    def put(self, key, value) -> None:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError
''',
    'test_cache.py': r'''
import unittest
from cache import LRUTTLCache


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class T(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()

    def make(self, capacity=2, ttl=10):
        return LRUTTLCache(capacity, ttl, clock=self.clock)

    def test_basic(self):
        c = self.make()
        c.put("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertIsNone(c.get("zz"))
        self.assertEqual(c.get("zz", "d"), "d")

    def test_lru_eviction_respects_get(self):
        c = self.make()
        c.put("a", 1)
        c.put("b", 2)
        c.get("a")
        c.put("c", 3)
        self.assertIsNone(c.get("b"))
        self.assertEqual((c.get("a"), c.get("c")), (1, 3))

    def test_expiry_boundary(self):
        c = self.make()
        c.put("a", 1)
        self.clock.now = 9.99
        self.assertEqual(c.get("a"), 1)
        self.clock.now = 10
        self.assertIsNone(c.get("a"))

    def test_get_does_not_extend_ttl(self):
        c = self.make()
        c.put("a", 1)
        self.clock.now = 5
        c.get("a")
        self.clock.now = 10
        self.assertIsNone(c.get("a"))

    def test_put_resets_ttl(self):
        c = self.make()
        c.put("a", 1)
        self.clock.now = 8
        c.put("a", 2)
        self.clock.now = 15
        self.assertEqual(c.get("a"), 2)

    def test_len_counts_live_only(self):
        c = self.make()
        c.put("a", 1)
        self.clock.now = 5
        c.put("b", 2)
        self.clock.now = 12
        self.assertEqual(len(c), 1)

    def test_expired_entries_free_capacity_first(self):
        c = self.make()
        c.put("a", 1)
        self.clock.now = 5
        c.put("b", 2)
        self.clock.now = 10
        c.put("c", 3)
        self.assertEqual((c.get("b"), c.get("c")), (2, 3))
        self.assertIsNone(c.get("a"))

    def test_overwrite_does_not_evict(self):
        c = self.make()
        c.put("a", 1)
        c.put("b", 2)
        c.put("a", 3)
        self.assertEqual((c.get("a"), c.get("b")), (3, 2))

    def test_invalid_args(self):
        with self.assertRaises(ValueError):
            LRUTTLCache(0, 10, clock=self.clock)
        with self.assertRaises(ValueError):
            LRUTTLCache(1, 0, clock=self.clock)


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'cache.py': r'''
import time
from collections import OrderedDict


class LRUTTLCache:
    """A least-recently-used cache whose entries also expire after `ttl` seconds."""

    def __init__(self, capacity: int, ttl: float, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        if ttl <= 0:
            raise ValueError("ttl must be > 0")
        self._capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._data = OrderedDict()

    def _purge(self, now):
        for key in [k for k, (_, exp) in self._data.items() if exp <= now]:
            del self._data[key]

    def get(self, key, default=None):
        now = self._clock()
        entry = self._data.get(key)
        if entry is None:
            return default
        value, expires_at = entry
        if expires_at <= now:
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value

    def put(self, key, value) -> None:
        now = self._clock()
        if key in self._data:
            del self._data[key]
        else:
            self._purge(now)
            if len(self._data) >= self._capacity:
                self._data.popitem(last=False)
        self._data[key] = (value, now + self._ttl)

    def __len__(self) -> int:
        self._purge(self._clock())
        return len(self._data)
''',
}
