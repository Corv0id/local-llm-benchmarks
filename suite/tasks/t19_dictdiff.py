"""Hard task: JSON-patch style diff and apply for nested dicts."""

CATEGORY = 'hard'

PROMPT = (
    'Implement diff(a, b) and apply(doc, ops) in dictdiff.py so that all tests in test_dictdiff.py '
    'pass. Follow the module docstring exactly: JSON-pointer paths with ~0/~1 escaping, recursion '
    'into nested dicts only (lists are atomic), deterministic op order, deep copies, and no '
    'mutation of inputs. Do not edit test files. Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'dictdiff.py': r'''
"""Diff and patch for nested dicts, in the spirit of JSON Patch (RFC 6902).

diff(a, b) -> list of ops turning dict a into dict b:
- {"op": "add", "path": p, "value": v} for keys only in b,
  {"op": "remove", "path": p} for keys only in a (no "value" key),
  {"op": "replace", "path": p, "value": v} for keys in both whose values differ.
- If both values are dicts, recurse instead of replacing. Anything else (including lists)
  is compared with == and replaced as a whole.
- Paths are JSON pointers: "/" + "/".join(keys), with "~" escaped as "~0" and "/" as "~1".
  Keys are strings.
- Op order: walk the sorted union of keys at each level; a key's ops (or its recursive ops)
  are emitted at that key's position.
- Values inside ops are deep copies (later changes to b must not affect the ops).
- a or b not a dict raises TypeError.

apply(doc, ops) -> a new dict; doc is not mutated.
- "add" and "replace" set the value (deep-copied) at the path; parents must exist.
- "remove" deletes the key; a missing key raises KeyError.
- Unknown op names raise ValueError.
- apply(a, diff(a, b)) == b for any dicts a and b.
"""


def diff(a, b):
    raise NotImplementedError


def apply(doc, ops):
    raise NotImplementedError
''',
    'test_dictdiff.py': r'''
import copy
import unittest
from dictdiff import apply, diff


class TestDiff(unittest.TestCase):
    def test_replace_remove_add(self):
        self.assertEqual(diff({"a": 1}, {"a": 2}), [{"op": "replace", "path": "/a", "value": 2}])
        self.assertEqual(diff({"a": 1}, {}), [{"op": "remove", "path": "/a"}])
        self.assertEqual(diff({}, {"b": {"c": 1}}), [{"op": "add", "path": "/b", "value": {"c": 1}}])

    def test_equal_is_empty(self):
        self.assertEqual(diff({"a": [1, {"b": 2}]}, {"a": [1, {"b": 2}]}), [])

    def test_nested_and_order(self):
        a = {"x": {"y": 1, "z": 2}, "k": 0}
        b = {"x": {"y": 1, "z": 3, "w": 4}}
        self.assertEqual(diff(a, b), [
            {"op": "remove", "path": "/k"},
            {"op": "add", "path": "/x/w", "value": 4},
            {"op": "replace", "path": "/x/z", "value": 3},
        ])

    def test_escaping(self):
        self.assertEqual(diff({}, {"a/b": 1, "m~n": 2}), [
            {"op": "add", "path": "/a~1b", "value": 1},
            {"op": "add", "path": "/m~0n", "value": 2},
        ])

    def test_lists_are_atomic_and_type_change(self):
        self.assertEqual(diff({"l": [1, 2]}, {"l": [1, 3]}), [{"op": "replace", "path": "/l", "value": [1, 3]}])
        self.assertEqual(diff({"d": {"x": 1}}, {"d": 5}), [{"op": "replace", "path": "/d", "value": 5}])

    def test_values_are_copies(self):
        b = {"n": {"deep": [1]}}
        ops = diff({}, b)
        b["n"]["deep"].append(2)
        self.assertEqual(ops[0]["value"], {"deep": [1]})

    def test_type_error(self):
        with self.assertRaises(TypeError):
            diff([], {})


class TestApply(unittest.TestCase):
    PAIRS = [
        ({}, {}),
        ({"a": 1}, {"b": 2}),
        ({"x": {"y": {"z": 1}}, "l": [1]}, {"x": {"y": {"z": 2, "q": None}}, "l": [2], "n": "s"}),
        ({"a/b": {"m~n": 1}}, {"a/b": {"m~n": 2, "~/": 3}}),
        ({"d": {"x": 1}}, {"d": [1, 2]}),
    ]

    def test_round_trip(self):
        for a, b in self.PAIRS:
            with self.subTest(a=a, b=b):
                self.assertEqual(apply(a, diff(a, b)), b)

    def test_no_mutation(self):
        a = {"x": {"y": 1}}
        before = copy.deepcopy(a)
        apply(a, [{"op": "replace", "path": "/x/y", "value": 2}])
        self.assertEqual(a, before)

    def test_errors(self):
        with self.assertRaises(KeyError):
            apply({}, [{"op": "remove", "path": "/missing"}])
        with self.assertRaises(ValueError):
            apply({}, [{"op": "move", "path": "/a"}])


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'dictdiff.py': r'''
"""Diff and patch for nested dicts, in the spirit of JSON Patch (RFC 6902)."""

import copy


def _escape(key):
    return key.replace("~", "~0").replace("/", "~1")


def _unescape(token):
    return token.replace("~1", "/").replace("~0", "~")


def diff(a, b, _path=""):
    if not isinstance(a, dict) or not isinstance(b, dict):
        raise TypeError("diff expects two dicts")
    ops = []
    for key in sorted(set(a) | set(b)):
        path = f"{_path}/{_escape(key)}"
        if key not in b:
            ops.append({"op": "remove", "path": path})
        elif key not in a:
            ops.append({"op": "add", "path": path, "value": copy.deepcopy(b[key])})
        elif isinstance(a[key], dict) and isinstance(b[key], dict):
            ops.extend(diff(a[key], b[key], path))
        elif a[key] != b[key]:
            ops.append({"op": "replace", "path": path, "value": copy.deepcopy(b[key])})
    return ops


def apply(doc, ops):
    result = copy.deepcopy(doc)
    for op in ops:
        name = op["op"]
        if name not in ("add", "replace", "remove"):
            raise ValueError(f"unknown op {name!r}")
        tokens = [_unescape(t) for t in op["path"].split("/")[1:]]
        parent = result
        for token in tokens[:-1]:
            parent = parent[token]
        last = tokens[-1]
        if name == "remove":
            del parent[last]
        else:
            parent[last] = copy.deepcopy(op["value"])
    return result
''',
}
