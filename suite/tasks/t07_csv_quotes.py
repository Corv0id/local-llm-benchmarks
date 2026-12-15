"""Bugfix task: CSV line parser."""

CATEGORY = 'bugfix'

PROMPT = (
    'The CSV parser mishandles quoted fields: test_csvline.py fails. Fix csvline.py so that all tests pass. '
    'Do not edit test files. Do not use the csv module. Run `python3 -m unittest -v` to confirm.'
)

FILES = {
    'csvline.py': r'''
def parse_line(line):
    """Split a CSV line into fields, honoring double-quoted fields."""
    return line.split(",")
''',
    'test_csvline.py': r'''
import unittest
from csvline import parse_line

class T(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_line('a,b,c'), ['a', 'b', 'c'])
    def test_quoted_comma(self):
        self.assertEqual(parse_line('a,"b,c",d'), ['a', 'b,c', 'd'])
    def test_escaped_quote(self):
        self.assertEqual(parse_line('"he said ""hi""",x'), ['he said "hi"', 'x'])
    def test_empty_field(self):
        self.assertEqual(parse_line('a,,b'), ['a', '', 'b'])
    def test_empty_line(self):
        self.assertEqual(parse_line(''), [''])
    def test_unterminated_quote(self):
        with self.assertRaises(ValueError):
            parse_line('"abc')

if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'csvline.py': r'''
def parse_line(line):
    """Split a CSV line into fields, honoring double-quoted fields."""
    fields = []
    field = []
    i = 0
    in_quotes = False
    while i < len(line):
        ch = line[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < len(line) and line[i + 1] == '"':
                    field.append('"')
                    i += 2
                    continue
                in_quotes = False
            else:
                field.append(ch)
        elif ch == '"':
            in_quotes = True
        elif ch == ',':
            fields.append(''.join(field))
            field = []
        else:
            field.append(ch)
        i += 1
    if in_quotes:
        raise ValueError("unterminated quote in line: %r" % line)
    fields.append(''.join(field))
    return fields
''',
}