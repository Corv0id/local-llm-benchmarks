"""Hard task: slugify with unicode folding."""

CATEGORY = 'feature'

PROMPT = (
    'Implement slugify in slug.py so that all tests in test_slug.py pass. Read the function '
    'docstring for the exact semantics (the special character replacements, NFKD folding, how '
    'runs of non-alphanumerics collapse into dashes, and how truncation works). Do not edit test '
    'files. Run `python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'slug.py': r'''
def slugify(text: str, max_len: int = 50) -> str:
    """Turn text into a URL slug.

    Rules, in order:
    - First replace the special letters: ss-like folds for German eszett, the
      ae ligature, slashed o, crossed d and stroked l. That means: the sharp s
      and its uppercase form become "ss", the ae ligature (both cases) becomes
      "ae", the slashed o (both cases) becomes "o", the crossed d (both cases)
      becomes "d", and the stroked l (both cases) becomes "l".
    - Then NFKD-normalise and drop all non-ASCII characters, then lowercase.
    - Every run of characters that are not [a-z0-9] becomes a single "-".
      Strip "-" from both ends.
    - Truncate the result to max_len characters, then strip any trailing "-".
    """
    raise NotImplementedError
''',
    'test_slug.py': r'''
import unittest
from slug import slugify


class T(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")
        self.assertEqual(slugify("  --Multiple   spaces--  "), "multiple-spaces")

    def test_folding(self):
        self.assertEqual(slugify("Crème Brûlée"), "creme-brulee")
        self.assertEqual(slugify("Straße"), "strasse")
        self.assertEqual(slugify("Łódź"), "lodz")
        self.assertEqual(slugify("Ærø ÆON"), "aero-aeon")

    def test_non_ascii_only(self):
        self.assertEqual(slugify("日本語"), "")

    def test_symbols(self):
        self.assertEqual(slugify("C++ & C#"), "c-c")

    def test_truncation(self):
        self.assertEqual(slugify("a" * 60), "a" * 50)
        self.assertEqual(slugify("abc def ghi", max_len=8), "abc-def")
        self.assertEqual(slugify("abc def", max_len=3), "abc")
        self.assertEqual(slugify("ab cd", max_len=2), "ab")


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'slug.py': r'''
import unicodedata

_FOLD = {
    0x00df: "ss",  # sharp s
    0x1e9e: "ss",  # uppercase sharp s
    0x00e6: "ae",  # ae ligature
    0x00c6: "ae",
    0x00f8: "o",   # slashed o
    0x00d8: "o",
    0x0111: "d",   # crossed d
    0x0110: "d",
    0x0142: "l",   # stroked l
    0x0141: "l",
}


def _keep(ch: str) -> bool:
    return ch.isascii() and (ch.isalnum())


def slugify(text: str, max_len: int = 50) -> str:
    """Turn text into a URL slug. See the spec in the task description."""
    folded = text.translate(_FOLD)
    decomposed = unicodedata.normalize("NFKD", folded)
    folded = "".join(ch for ch in decomposed if ch.isascii()).lower()
    out = []
    dash = False
    for ch in folded:
        if ch.isascii() and (ch.isalnum()):
            if dash and out:
                out.append("-")
            dash = False
            out.append(ch)
        else:
            dash = True
    slug = "".join(out)
    return slug[:max_len].rstrip("-")
''',
}