# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Unit tests for server-side form validation (app/forms)."""

import pytest
from werkzeug.datastructures import MultiDict

from app.forms.auth_forms import RegisterForm
from app.forms.case_forms import CaseForm, MessageForm, StatusForm
from app.forms.validators import options

GOOD_REGISTRATION = {
    "full_name": "Asha Verma",
    "student_number": "2400101",
    "course": "MSc Data Science",
    "email": "asha.verma@student.example.ac.uk",
    "password": "Blue-Kettle-Rain-42",
    "confirm_password": "Blue-Kettle-Rain-42",
    "privacy_ack": "y",
}


def _form(app, cls, data, **kwargs):
    """Build a form as if it was posted, with CSRF switched off for the unit test only."""
    with app.test_request_context(method="POST", data=data):
        form = cls(formdata=MultiDict(data), meta={"csrf": False}, **kwargs)
        valid = form.validate()
        return valid, form.errors


def test_valid_registration_passes(app):
    """TC-U-06"""
    assert _form(app, RegisterForm, GOOD_REGISTRATION) == (True, {})


@pytest.mark.parametrize("number", ["240010", "24001011", "24OO101", "2400 101", ""])
def test_student_id_must_be_seven_digits(app, number):
    """TC-U-06"""
    valid, errors = _form(app, RegisterForm, {**GOOD_REGISTRATION, "student_number": number})
    assert not valid and "student_number" in errors


@pytest.mark.parametrize("name", ["<script>x</script>", "Robert'); DROP TABLE users;--", "A", "J0hn Smith", "Asha\x00Verma"])
def test_bad_names_are_rejected(app, name):
    """TC-U-06: names allow letters with spaces, hyphens, apostrophes and dots only."""
    valid, errors = _form(app, RegisterForm, {**GOOD_REGISTRATION, "full_name": name})
    assert not valid and "full_name" in errors


@pytest.mark.parametrize("name", ["Asha Verma", "Mary-Jane O'Neil", "J. R. Tolkien", "Zoë Saldana", "प्रशांत"])
def test_real_world_names_are_accepted(app, name):
    """TC-U-06: the name rule must not block real names, including non-English letters."""
    valid, errors = _form(app, RegisterForm, {**GOOD_REGISTRATION, "full_name": name})
    assert valid, errors


def test_email_outside_university_domain_is_rejected(app):
    """TC-U-06: only the configured student domain may self-register."""
    app.config["STUDENT_EMAIL_DOMAIN"] = "student.example.ac.uk"
    valid, errors = _form(app, RegisterForm, {**GOOD_REGISTRATION, "email": "asha@gmail.com"})
    assert not valid and "email" in errors


def test_passwords_must_match(app):
    """TC-U-06"""
    valid, errors = _form(app, RegisterForm, {**GOOD_REGISTRATION, "confirm_password": "Something-Else-99"})
    assert not valid and "confirm_password" in errors


def test_privacy_notice_must_be_acknowledged(app):
    """TC-U-06: transparency requirement ER-01."""
    data = dict(GOOD_REGISTRATION)
    del data["privacy_ack"]
    valid, errors = _form(app, RegisterForm, data)
    assert not valid and "privacy_ack" in errors


def test_registration_form_has_no_role_field(app):
    """TC-U-06 / T-22: there is no way to choose a role while registering."""
    with app.test_request_context():
        assert not hasattr(RegisterForm(meta={"csrf": False}), "role")


GOOD_CASE = {"category": "Wellbeing", "title": "Feeling overwhelmed",
             "description": "I have been struggling to keep up with my deadlines this month.", "privacy_ack": "y"}


def test_valid_case_passes(app):
    """TC-U-06"""
    assert _form(app, CaseForm, GOOD_CASE) == (True, {})


@pytest.mark.parametrize("category", ["Medical", "wellbeing ", "", "Wellbeing' OR '1'='1"])
def test_category_must_come_from_the_allow_list(app, category):
    """TC-U-06: tampered select values are refused."""
    valid, errors = _form(app, CaseForm, {**GOOD_CASE, "category": category})
    assert not valid and "category" in errors


@pytest.mark.parametrize("field,value", [("title", "Hi"), ("title", "x" * 121),
                                         ("description", "too short"), ("description", "y" * 4001)])
def test_length_limits(app, field, value):
    """TC-U-06: length limits protect storage and the layout."""
    valid, errors = _form(app, CaseForm, {**GOOD_CASE, field: value})
    assert not valid and field in errors


def test_control_characters_are_rejected_but_new_lines_allowed(app):
    """TC-U-06"""
    ok, _ = _form(app, MessageForm, {"body": "Line one\nLine two"})
    bad, errors = _form(app, MessageForm, {"body": "Hidden\x07bell"})
    assert ok and not bad and "body" in errors


def test_status_must_be_one_of_the_offered_choices(app):
    """TC-U-06: a status that the workflow did not offer fails validation."""
    with app.test_request_context(method="POST", data={"status": "Closed"}):
        form = StatusForm(formdata=MultiDict({"status": "Closed"}), meta={"csrf": False})
        form.status.choices = options([("Awaiting Student", "Awaiting Student")])
        assert not form.validate()
