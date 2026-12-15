"""Hard task: token-bucket rate limiter with an injected clock."""

CATEGORY = 'feature'

PROMPT = (
    'Implement TokenBucket in ratelimit.py so that all tests in test_ratelimit.py pass. Read the '
    'class docstring for the exact semantics (starting state, continuous refill, cost handling, '
    'and which arguments are invalid). Do not edit test files. Run `python3 -m unittest -v` to '
    'confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'ratelimit.py': r'''
import time


class TokenBucket:
    """A token-bucket rate limiter with an injectable clock.

    Rules:
    - rate <= 0 or capacity < 1 raises ValueError.
    - The bucket starts full (capacity tokens) and refills continuously at
      `rate` tokens per second, never exceeding capacity.
    - allow(cost=1) consumes `cost` tokens if at least `cost` are available and
      returns True. Otherwise it returns False and consumes nothing.
    - available() returns the current number of tokens.
    - allow raises ValueError if cost <= 0 or cost > capacity.
    - `clock` is a zero-argument function returning the current time in seconds
      (defaults to time.monotonic).
    """

    def __init__(self, rate: float, capacity: int, clock=time.monotonic):
        raise NotImplementedError

    def allow(self, cost: float = 1) -> bool:
        raise NotImplementedError

    def available(self) -> float:
        raise NotImplementedError
''',
    'test_ratelimit.py': r'''
import unittest
from ratelimit import TokenBucket


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class T(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.bucket = TokenBucket(rate=1, capacity=3, clock=self.clock)

    def test_starts_full(self):
        self.assertTrue(self.bucket.allow())
        self.assertTrue(self.bucket.allow())
        self.assertTrue(self.bucket.allow())
        self.assertFalse(self.bucket.allow())

    def test_refill(self):
        for _ in range(3):
            self.assertTrue(self.bucket.allow())
        self.clock.now = 0.5
        self.assertFalse(self.bucket.allow())
        self.clock.now = 1.0
        self.assertTrue(self.bucket.allow())
        self.assertAlmostEqual(self.bucket.available(), 0.0, places=6)

    def test_cap_at_capacity(self):
        self.clock.now = 100
        self.assertAlmostEqual(self.bucket.available(), 3.0, places=6)

    def test_cost(self):
        self.assertTrue(self.bucket.allow())
        self.assertTrue(self.bucket.allow())
        self.assertFalse(self.bucket.allow(2))
        self.assertAlmostEqual(self.bucket.available(), 1.0, places=6)
        self.clock.now = 10
        self.assertTrue(self.bucket.allow(2))

    def test_invalid_init(self):
        with self.assertRaises(ValueError):
            TokenBucket(rate=0, capacity=3, clock=self.clock)
        with self.assertRaises(ValueError):
            TokenBucket(rate=-1, capacity=3, clock=self.clock)
        with self.assertRaises(ValueError):
            TokenBucket(rate=1, capacity=0, clock=self.clock)

    def test_invalid_cost(self):
        with self.assertRaises(ValueError):
            self.bucket.allow(0)
        with self.assertRaises(ValueError):
            self.bucket.allow(-1)
        with self.assertRaises(ValueError):
            self.bucket.allow(4)


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'ratelimit.py': r'''
import time


class TokenBucket:
    """A token-bucket rate limiter with an injectable clock.

    Starts full, refills continuously at `rate` tokens per second capped at
    capacity. allow(cost=1) consumes cost tokens only if they are available.
    """

    def __init__(self, rate: float, capacity: int, clock=time.monotonic):
        if rate <= 0:
            raise ValueError("rate must be > 0")
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._rate = rate
        self._capacity = capacity
        self._clock = clock
        self._tokens = float(capacity)
        self._last = clock()

    def _refill(self):
        now = self._clock()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self._capacity, self._tokens + self._rate * elapsed)
            self._last = now

    def allow(self, cost: float = 1) -> bool:
        if cost <= 0:
            raise ValueError("cost must be > 0")
        if cost > self._capacity:
            raise ValueError("cost exceeds capacity")
        self._refill()
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False

    def available(self) -> float:
        self._refill()
        return self._tokens
''',
}