"""Hard task: compare semantic versions with prerelease rules."""

CATEGORY = 'feature'

PROMPT = (
    'Implement compare in semver.py so that all tests in test_semver.py pass. Read the function '
    'docstring for the exact semantics (version format, how prerelease and build metadata are '
    'ranked, identifier comparison, and which inputs are invalid). Do not edit test files. '
    'Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'semver.py': r'''
def compare(a: str, b: str) -> int:
    """Compare two semantic versions and return -1, 0 or 1.

    Rules:
    - A version is MAJOR.MINOR.PATCH, with an optional "-prerelease" suffix
      (dot-separated identifiers) and an optional "+build" suffix.
    - Build metadata is ignored: "1.0.0+build.5" equals "1.0.0".
    - Core numeric identifiers compare numerically, so 10 > 9.
    - In prerelease identifiers, numeric identifiers rank below alphanumeric ones.
    - A version with a prerelease ranks below the same version without one.
    - When one prerelease is a prefix of the other, the shorter one ranks lower.
    - Invalid versions raise ValueError: a wrong number of core parts, non-digit
      core parts, leading zeros in core parts (e.g. "01.2.3"), or an empty string.
    """
    raise NotImplementedError
''',
    'test_semver.py': r'''
import unittest
from semver import compare


class T(unittest.TestCase):
    def test_core(self):
        self.assertEqual(compare("1.0.0", "2.0.0"), -1)
        self.assertEqual(compare("1.10.0", "1.9.0"), 1)
        self.assertEqual(compare("1.2.3", "1.2.3"), 0)
        self.assertEqual(compare("2.0.0", "1.9.9"), 1)

    def test_prerelease(self):
        self.assertEqual(compare("1.0.0-alpha", "1.0.0"), -1)
        self.assertEqual(compare("1.0.0-alpha", "1.0.0-alpha.1"), -1)
        self.assertEqual(compare("1.0.0-alpha.1", "1.0.0-alpha.beta"), -1)
        self.assertEqual(compare("1.0.0-beta.2", "1.0.0-beta.11"), -1)
        self.assertEqual(compare("1.0.0-rc.1", "1.0.0-beta.11"), 1)

    def test_build_metadata_ignored(self):
        self.assertEqual(compare("1.0.0+build.5", "1.0.0"), 0)
        self.assertEqual(compare("1.0.0+build.5", "1.0.0+build.9"), 0)

    def test_symmetry(self):
        self.assertEqual(compare("1.0.0", "1.0.0-alpha"), 1)
        self.assertEqual(compare("1.0.0-beta.11", "1.0.0-rc.1"), -1)

    def test_invalid(self):
        for bad in ["1.2", "1.2.x", "01.2.3", ""]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    compare(bad, "1.0.0")
                with self.assertRaises(ValueError):
                    compare("1.0.0", bad)


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'semver.py': r'''
def _parse(version: str):
    if not isinstance(version, str) or version == "":
        raise ValueError(f"invalid version: {version!r}")
    build = None
    if "+" in version:
        version, build = version.split("+", 1)
    prerelease = None
    if "-" in version:
        core, prerelease = version.split("-", 1)
    else:
        core = version
    parts = core.split(".")
    if len(parts) != 3:
        raise ValueError(f"invalid version: {version!r}")
    numbers = []
    for part in parts:
        if not part.isdigit():
            raise ValueError(f"invalid version: {version!r}")
        if len(part) > 1 and part[0] == "0":
            raise ValueError(f"invalid version: {version!r}")
        numbers.append(int(part))
    pre_ids = None
    if prerelease is not None:
        if prerelease == "":
            raise ValueError(f"invalid version: {version!r}")
        pre_ids = []
        for ident in prerelease.split("."):
            if ident == "":
                raise ValueError(f"invalid version: {version!r}")
            pre_ids.append(ident)
    return tuple(numbers), pre_ids, build


def _compare_pre(a, b):
    for x, y in zip(a, b):
        x_num = x.isdigit()
        y_num = y.isdigit()
        if x_num and y_num:
            xi, yi = int(x), int(y)
            if xi != yi:
                return -1 if xi < yi else 1
        elif x_num != y_num:
            return -1 if x_num else 1
        else:
            if x != y:
                return -1 if x < y else 1
    if len(a) != len(b):
        return -1 if len(a) < len(b) else 1
    return 0


def compare(a: str, b: str) -> int:
    """Compare two semantic versions and return -1, 0 or 1.

    See the module spec: build metadata is ignored, prerelease ranks below the
    release, numeric identifiers rank below alphanumeric ones, and invalid
    versions raise ValueError.
    """
    an, ap, _ = _parse(a)
    bn, bp, _ = _parse(b)
    for x, y in zip(an, bn):
        if x != y:
            return -1 if x < y else 1
    if (ap is None) != (bp is None):
        return -1 if ap is not None else 1
    if ap is not None:
        result = _compare_pre(ap, bp)
        if result:
            return result
    return 0
''',
}