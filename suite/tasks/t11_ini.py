"""Hard task: INI-style config reader with typed getters."""

CATEGORY = 'feature'

PROMPT = (
    'Implement parse in ini.py so that all tests in test_ini.py pass. Do not use configparser. '
    'Read the parse docstring for the exact semantics (sections, case-sensitivity, comments, '
    'error cases and the typed getters on the returned Config). Do not edit test files. Run '
    '`python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'ini.py': r'''
def parse(text: str):
    """Parse INI-style text and return a Config object. Do not use configparser.

    Parsing rules:
    - Sections are written as [name]. Section names are case-sensitive and
      Config.sections() returns them in file order.
    - Entry lines are `key = value`. Keys are case-insensitive. Surrounding
      whitespace is stripped from keys and values, and the value may contain
      "=" (only the first "=" separates key from value).
    - Lines starting with ";" or "#" are comments. Blank lines are ignored.
    - A key appearing before any section raises ValueError.
    - A non-blank, non-comment line that is neither a section nor contains "="
      raises ValueError whose message contains "line N" (N is the 1-based
      line number).
    - A duplicate key in the same section: the last one wins.

    Config methods:
    - get(section, key, default=<missing>) returns the value as a str. A
      missing key or a missing section raises KeyError unless a default is
      given.
    - get_int(section, key, default=<missing>) and get_float(...): same
      signature, converting the stored string.
    - get_bool(section, key, default=<missing>): accepts true/false/yes/no/on/off/1/0
      in any case; anything else raises ValueError.
    """
    raise NotImplementedError
''',
    'test_ini.py': r'''
import unittest
from ini import parse


class T(unittest.TestCase):
    def test_basic(self):
        cfg = parse("[server]\nhost = example.com\nport = 8080\n")
        self.assertEqual(cfg.sections(), ["server"])
        self.assertEqual(cfg.get("server", "host"), "example.com")
        self.assertEqual(cfg.get("server", "port"), "8080")

    def test_case_rules(self):
        cfg = parse("[Server]\nHost = a\nPORT=1\n\n# comment\n; another\nhost = b\n")
        self.assertEqual(cfg.get("Server", "host"), "b")
        self.assertEqual(cfg.get("Server", "PORT"), "1")
        with self.assertRaises(KeyError):
            cfg.get("server", "host")

    def test_value_with_equals(self):
        cfg = parse("[a]\nexpr = x = y\n")
        self.assertEqual(cfg.get("a", "expr"), "x = y")

    def test_sections_order(self):
        cfg = parse("[b]\nk=1\n[a]\nk=2\n[b]\nj=3\n")
        self.assertEqual(cfg.sections(), ["b", "a"])
        self.assertEqual(cfg.get("b", "j"), "3")
        self.assertEqual(cfg.get("a", "k"), "2")

    def test_duplicate_key_last_wins(self):
        cfg = parse("[s]\nk = 1\nk = 2\n")
        self.assertEqual(cfg.get("s", "k"), "2")

    def test_key_before_section(self):
        with self.assertRaises(ValueError):
            parse("key = value\n")

    def test_malformed_line_number(self):
        with self.assertRaises(ValueError) as cm:
            parse("[s]\na = 1\nthis is broken\n")
        self.assertIn("line 3", str(cm.exception))

    def test_defaults_and_missing(self):
        cfg = parse("[s]\nk = 1\n")
        self.assertEqual(cfg.get("s", "nope", "dflt"), "dflt")
        self.assertEqual(cfg.get("other", "k", "dflt"), "dflt")
        with self.assertRaises(KeyError):
            cfg.get("s", "nope")
        with self.assertRaises(KeyError):
            cfg.get("other", "k")

    def test_typed_getters(self):
        cfg = parse("[s]\ni = 42\nf = 1.5\nb1 = True\nb2 = no\nb3 = on\nb4 = 0\n")
        self.assertEqual(cfg.get_int("s", "i"), 42)
        self.assertAlmostEqual(cfg.get_float("s", "f"), 1.5)
        self.assertIs(cfg.get_bool("s", "b1"), True)
        self.assertIs(cfg.get_bool("s", "b2"), False)
        self.assertIs(cfg.get_bool("s", "b3"), True)
        self.assertIs(cfg.get_bool("s", "b4"), False)
        self.assertEqual(cfg.get_int("s", "nope", 7), 7)

    def test_bad_bool(self):
        cfg = parse("[s]\nb = maybe\n")
        with self.assertRaises(ValueError):
            cfg.get_bool("s", "b")


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'ini.py': r'''
_MISSING = object()

_TRUE = {"true", "yes", "on", "1"}
_FALSE = {"false", "no", "off", "0"}


class Config:
    def __init__(self):
        self._order = []
        self._data = {}

    def sections(self):
        return list(self._order)

    def _lookup(self, section, key, default):
        data = self._data.get(section)
        if data is None:
            if default is _MISSING:
                raise KeyError(f"no section: {section!r}")
            return default
        value = data.get(key.lower())
        if value is None:
            if default is _MISSING:
                raise KeyError(f"no key: {section!r}/{key!r}")
            return default
        return value

    def get(self, section, key, default=_MISSING):
        return self._lookup(section, key, default)

    def get_int(self, section, key, default=_MISSING):
        value = self._lookup(section, key, default)
        return default if value is _MISSING else int(value)

    def get_float(self, section, key, default=_MISSING):
        value = self._lookup(section, key, default)
        return default if value is _MISSING else float(value)

    def get_bool(self, section, key, default=_MISSING):
        value = self._lookup(section, key, default)
        if value is _MISSING:
            return default
        low = value.strip().lower()
        if low in _TRUE:
            return True
        if low in _FALSE:
            return False
        raise ValueError(f"not a boolean: {value!r}")


def parse(text: str):
    """Parse INI-style text and return a Config. See the task spec."""
    cfg = Config()
    current = None
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        if line.startswith("["):
            if not line.endswith("]"):
                raise ValueError(f"malformed section on line {lineno}")
            current = line[1:-1]
            if current not in cfg._data:
                cfg._data[current] = {}
                cfg._order.append(current)
            continue
        if "=" not in line:
            raise ValueError(f"malformed line {lineno}")
        if current is None:
            raise ValueError(f"key before any section on line {lineno}")
        key, value = line.split("=", 1)
        cfg._data[current][key.strip().lower()] = value.strip()
    return cfg
''',
}