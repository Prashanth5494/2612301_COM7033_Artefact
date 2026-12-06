"""Reusable server-side validators and filters.

Browser checks such as `required` and `maxlength` only help honest users; an
attacker can send any request directly. So every rule is checked again here.
"""

import re

from flask import current_app
from wtforms.validators import ValidationError

from ..security.passwords import check_password_policy

# Control characters (except tab, line feed and carriage return) have no place
# in names or messages and can be used to hide or confuse text.
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# Words made of letters (any language), joined by spaces, apostrophes, dots or hyphens.
_PERSON_NAME = re.compile(r"^[^\W\d_]+(?:[ '.\-]+[^\W\d_]+)*\.?$")
# Course names: letters, digits, spaces and a few common punctuation marks.
_COURSE = re.compile(r"^[\w &(),.'/:+\-]+$")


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


class PersonName:
    def __call__(self, form, field):
        if field.data and not _PERSON_NAME.match(field.data):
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
