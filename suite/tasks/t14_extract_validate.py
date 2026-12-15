"""Refactor task: extract duplicated user validation into a validation.py helper."""

CATEGORY = 'refactor'

PROMPT = (
    'Refactor users.py without changing its behaviour. Both create_user and update_user '
    'duplicate the same inline validation: the email must match EMAIL_RE, and the age must be '
    'an int from 13 to 120 inclusive, otherwise ValueError. Move the validation into a new '
    'validation.py module with validate_user_fields(email, age), where either argument may be '
    'None to skip that check, and move EMAIL_RE into validation.py as well. users.py must '
    'import it as `from validation import validate_user_fields` and call it from both '
    'functions; the users.py source must no longer mention EMAIL_RE. Behaviour must stay '
    'exactly the same. Make all tests in test_users.py pass. Do not edit test files. Run '
    '`python3 -m unittest -v` to confirm.'
)

# Each value starts with a newline after r''' that the loader strips.
FILES = {
    'users.py': r'''
import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


def create_user(email, age):
    if not EMAIL_RE.match(email):
        raise ValueError("invalid email")
    if not isinstance(age, int) or isinstance(age, bool) or not 13 <= age <= 120:
        raise ValueError("age must be an int from 13 to 120")
    return {"email": email.lower(), "age": age}


def update_user(user, email=None, age=None):
    new_email = user["email"] if email is None else email
    new_age = user["age"] if age is None else age
    if not EMAIL_RE.match(new_email):
        raise ValueError("invalid email")
    if not isinstance(new_age, int) or isinstance(new_age, bool) or not 13 <= new_age <= 120:
        raise ValueError("age must be an int from 13 to 120")
    return {"email": new_email.lower(), "age": new_age}
''',
    'test_users.py': r'''
import unittest
from unittest import mock
import users
from users import create_user, update_user


class Behaviour(unittest.TestCase):
    def test_create_user_ok(self):
        self.assertEqual(create_user("A@B.co", 30), {"email": "a@b.co", "age": 30})

    def test_create_user_bad_email_raises(self):
        with self.assertRaises(ValueError):
            create_user("not-an-email", 30)

    def test_create_user_bad_ages_raise(self):
        for bad in (12, 121, "thirty"):
            with self.assertRaises(ValueError):
                create_user("a@b.co", bad)

    def test_update_partial(self):
        user = create_user("a@b.co", 30)
        self.assertEqual(update_user(user, age=40), {"email": "a@b.co", "age": 40})
        self.assertEqual(update_user(user, email="C@D.co"), {"email": "c@d.co", "age": 30})
        self.assertEqual(user, {"email": "a@b.co", "age": 30})  # unchanged copy

    def test_update_bad_values_raise(self):
        user = create_user("a@b.co", 30)
        with self.assertRaises(ValueError):
            update_user(user, email="bad")
        with self.assertRaises(ValueError):
            update_user(user, age=12)


class UsesHelper(unittest.TestCase):
    def test_create_user_calls_validate_user_fields(self):
        with mock.patch("users.validate_user_fields") as validate:
            create_user("a@b.co", 30)
        self.assertEqual(validate.call_count, 1)

    def test_update_user_calls_validate_user_fields(self):
        with mock.patch("users.validate_user_fields") as validate:
            update_user({"email": "a@b.co", "age": 30}, age=40)
        self.assertEqual(validate.call_count, 1)

    def test_users_source_has_no_email_re(self):
        with open("users.py") as f:
            source = f.read()
        self.assertNotIn("EMAIL_RE", source)

    def test_validate_returns_none(self):
        import validation
        self.assertIsNone(validation.validate_user_fields("a@b.co", 30))


if __name__ == "__main__":
    unittest.main()
''',
}

SOLUTION = {
    'validation.py': r'''
import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


def validate_user_fields(email, age):
    """Validate user fields; either may be None to skip that check.

    Raises ValueError when the email does not match EMAIL_RE or the age is not an
    int from 13 to 120 inclusive. Returns None on success.
    """
    if email is not None and not EMAIL_RE.match(email):
        raise ValueError("invalid email")
    if age is not None and (not isinstance(age, int) or isinstance(age, bool) or not 13 <= age <= 120):
        raise ValueError("age must be an int from 13 to 120")
''',
    'users.py': r'''
from validation import validate_user_fields


def create_user(email, age):
    validate_user_fields(email, age)
    return {"email": email.lower(), "age": age}


def update_user(user, email=None, age=None):
    validate_user_fields(email, age)
    new_email = user["email"] if email is None else email
    new_age = user["age"] if age is None else age
    return {"email": new_email.lower(), "age": new_age}
''',
}