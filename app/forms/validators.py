# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Reusable server-side validators and filters.

Browser checks such as `required` and `maxlength` only help honest users; an
attacker can send any request directly. So every rule is checked again here.
"""

import re
import unicodedata

from flask import current_app
from wtforms.fields.choices import SelectChoice
from wtforms.validators import ValidationError

from ..security.passwords import check_password_policy

# Control characters (except tab, line feed and carriage return) have no place
# in names or messages and can be used to hide or confuse text.
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# Separators allowed between parts of a name.
_NAME_SEPARATORS = set(" '.-")
# Course names: letters, digits, spaces and a few common punctuation marks.
_COURSE = re.compile(r"^[\w &(),.'/:+\-]+$")


def options(pairs) -> list[SelectChoice]:
    """Build SelectField choices from (value, label) pairs (WTForms 3.3 style)."""
    return [SelectChoice(str(value), label) for value, label in pairs]


def strip_text(value):
    """WTForms filter: remove spaces at the start and end."""
    return value.strip() if isinstance(value, str) else value


def normalise_newlines(value):
    """WTForms filter for text areas: one kind of line break, no trailing spaces."""
    if isinstance(value, str):
        return value.replace("\r\n", "\n").replace("\r", "\n").strip()
    return value


class NoControlCharacters:
    def __init__(self, allow_newlines: bool = False):
        self.allow_newlines = allow_newlines

    def __call__(self, form, field):
        data = field.data or ""
        if _CONTROL_CHARS.search(data) or (not self.allow_newlines and ("\n" in data or "\r" in data)):
            raise ValidationError("This field contains characters that are not allowed.")


def _is_letter_or_mark(char: str) -> bool:
    # Unicode letters (L*) and combining marks (M*). Marks are needed for many
    # scripts, for example the vowel signs in Hindi or Telugu names.
    return unicodedata.category(char)[0] in ("L", "M")


class PersonName:
    """Names in any language: letters and combining marks, with spaces,
    apostrophes, hyphens or full stops between the parts. No digits, symbols or
    markup characters such as < > ; are allowed."""

    def __call__(self, form, field):
        name = field.data or ""
        if not name:
            return
        allowed = all(_is_letter_or_mark(c) or c in _NAME_SEPARATORS for c in name)
        starts_ok = unicodedata.category(name[0])[0] == "L"
        ends_ok = _is_letter_or_mark(name[-1]) or name[-1] == "."
        if not (allowed and starts_ok and ends_ok):
            raise ValidationError("Use letters only, with spaces, hyphens, apostrophes or full stops between names.")


class CourseName:
    def __call__(self, form, field):
        if field.data and not _COURSE.match(field.data):
            raise ValidationError("Use letters, numbers, spaces and simple punctuation only.")


class PasswordPolicy:
    """Apply the password policy. The email and student ID are read from other
    fields of the same form (or from the logged-in user) when available."""

    def __init__(self, email_field: str | None = None, student_field: str | None = None):
        self.email_field = email_field
        self.student_field = student_field

    def __call__(self, form, field):
        email = getattr(form, self.email_field).data if self.email_field else getattr(form, "user_email", None)
        student = getattr(form, self.student_field).data if self.student_field else getattr(form, "user_student_number", None)
        problems = check_password_policy(
            field.data or "",
            email=email,
            student_number=student,
            min_length=current_app.config["PASSWORD_MIN_LENGTH"],
            max_length=current_app.config["PASSWORD_MAX_LENGTH"],
        )
        if problems:
            raise ValidationError(" ".join(problems))
