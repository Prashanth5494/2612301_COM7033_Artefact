# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Unit tests for database constraints, repositories, models, config and helpers."""

import logging
import sqlite3

import pytest

from app.config import BaseConfig, DevelopmentConfig, ProductionConfig, get_config
from app.db import get_db, transaction
from app.logging_setup import SingleLineFilter
from app.models import User
from app.repositories import audit_repo, cases_repo, users_repo
from app.security.crypto import generate_key
from app.utils import format_local, now_iso


# ---------------------------------------------------------------- TC-U-10 database constraints

def _insert(role="student", email="x@student.example.ac.uk"):
    with transaction("users"):
        return users_repo.insert_user(email, "Test User", "hash", role, False, now_iso())


def test_role_check_constraint(app_ctx):
    """TC-U-10: the database itself refuses an unknown role."""
    with pytest.raises(sqlite3.IntegrityError):
        _insert(role="superuser")


def test_email_is_unique_ignoring_case(app_ctx):
    """TC-U-10"""
    _insert(email="Asha@student.example.ac.uk")
    with pytest.raises(sqlite3.IntegrityError):
        _insert(email="asha@STUDENT.example.ac.uk")


def test_status_and_category_check_constraints(app_ctx):
    """TC-U-10"""
    db = get_db("cases")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO support_cases (student_user_id, category, title_enc, description_enc, status, "
                   "submitted_at, updated_at) VALUES (1, 'Wellbeing', 't', 'd', 'Lost', 'x', 'x')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO support_cases (student_user_id, category, title_enc, description_enc, "
                   "submitted_at, updated_at) VALUES (1, 'Medical', 't', 'd', 'x', 'x')")


def test_only_closed_cases_can_be_archived_in_the_database(app_ctx):
    """TC-U-10: second line of defence for the archive rule."""
    with transaction("cases"):
        case_id, _ = cases_repo.insert_case(1, "Other", "t", "d", now_iso())
    with pytest.raises(sqlite3.IntegrityError):
        get_db("cases").execute("UPDATE support_cases SET is_archived = 1 WHERE id = ?", (case_id,))


def test_reference_format_and_cascade_delete(app_ctx):
    """TC-U-10: readable unique reference; deleting a case removes its notes and history."""
    now = now_iso()
    with transaction("cases"):
        case_id, reference = cases_repo.insert_case(1, "Academic", "t", "d", now)
        cases_repo.insert_note(case_id, 2, "n", now)
        cases_repo.insert_update(case_id, 1, "student", "u", now)
        cases_repo.insert_history(case_id, 1, "CREATED", None, "New", now)
        cases_repo.set_status(case_id, "Closed", now)
        cases_repo.set_archived(case_id, 3, now)
    assert reference == f"SR-{now[:4]}-{case_id:05d}"
    with transaction("cases"):
        cases_repo.delete_case(case_id)
    db = get_db("cases")
    for table in ("staff_notes", "case_updates", "case_history"):
        assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0  # noqa: S608 - fixed table names in a test


def test_transaction_rolls_back_on_error(app_ctx):
    """TC-U-10: a failure half-way leaves no partial data."""
    with pytest.raises(RuntimeError):
        with transaction("users"):
            users_repo.insert_user("half@student.example.ac.uk", "Half Done", "h", "student", False, now_iso())
            raise RuntimeError("simulated crash")
    assert users_repo.get_by_email("half@student.example.ac.uk") is None


def test_get_many_and_lookup_helpers(app_ctx):
    """TC-U-10: several users in one parameterised query."""
    a, b = _insert(email="a@student.example.ac.uk"), _insert(email="b@student.example.ac.uk")
    found = users_repo.get_many([a, b, None, 999])
    assert set(found) == {a, b}
    assert users_repo.get_many([]) == {}


def test_search_filters_use_fixed_sql(app_ctx):
    """TC-U-10: filter values are bound parameters, never part of the SQL text."""
    now = now_iso()
    with transaction("cases"):
        cases_repo.insert_case(1, "Wellbeing", "t", "d", now)
        cases_repo.insert_case(2, "Financial", "t", "d", now)
    rows, total = cases_repo.search_cases({"category": "Wellbeing"}, 10, 0)
    assert total == 1 and rows[0]["category"] == "Wellbeing"
    rows, total = cases_repo.search_cases({"category": "Wellbeing' OR '1'='1"}, 10, 0)
    assert total == 0
    rows, total = cases_repo.search_cases({"assign_mode": "none"}, 10, 0)
    assert total == 2


def test_audit_like_search_escapes_wildcards(app_ctx):
    """TC-U-10: % typed by a user is matched literally, not as a wildcard."""
    from app.audit import record_event

    record_event("LOGIN_FAILED", outcome="failure", actor_label="someone@example.ac.uk")
    assert audit_repo.list_entries({"actor": "%"}, 10, 0)[1] == 0
    assert audit_repo.list_entries({"actor": "someone"}, 10, 0)[1] == 1


# ---------------------------------------------------------------- TC-U-11 configuration

def test_missing_secrets_stop_start_up():
    """TC-U-11 / TC-S-30: fail securely."""
    with pytest.raises(RuntimeError) as info:
        ProductionConfig.validate({"SECRET_KEY": "", "FIELD_ENCRYPTION_KEYS": [], "AUDIT_HMAC_KEY": None})
    assert "SECRET_KEY" in str(info.value)


def test_invalid_fernet_key_is_refused():
    """TC-U-11"""
    with pytest.raises(RuntimeError):
        BaseConfig.validate({"SECRET_KEY": "s" * 40, "FIELD_ENCRYPTION_KEYS": ["not-a-key"], "AUDIT_HMAC_KEY": "a" * 40})


def test_production_refuses_debug_and_demo_tools():
    """TC-U-11"""
    good = {"SECRET_KEY": "s" * 40, "FIELD_ENCRYPTION_KEYS": [generate_key()], "AUDIT_HMAC_KEY": "a" * 40,
            "SESSION_COOKIE_SECURE": True, "FORCE_HTTPS": True}
    ProductionConfig.validate(good)
    with pytest.raises(RuntimeError):
        ProductionConfig.validate({**good, "DEBUG": True})
    with pytest.raises(RuntimeError):
        ProductionConfig.validate({**good, "DEMO_TOOLS_ENABLED": True})


def test_unknown_environment_falls_back_to_production():
    """TC-U-11: secure default."""
    assert get_config("something-else") is ProductionConfig
    assert get_config("development") is DevelopmentConfig
    assert ProductionConfig.SESSION_COOKIE_SECURE and ProductionConfig.FORCE_HTTPS and not ProductionConfig.DEBUG


# ---------------------------------------------------------------- TC-U-12 helpers and models

def test_local_time_formatting_handles_british_summer_time():
    """TC-U-12: stored UTC is shown in UK local time."""
    assert format_local("2026-07-01T12:00:00+00:00") == "01 Jul 2026, 13:00"
    assert format_local("2026-12-01T12:00:00+00:00") == "01 Dec 2026, 12:00"
    assert format_local(None) == ""


def test_log_filter_removes_line_breaks():
    """TC-U-12: log injection protection."""
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "user %s", ("evil\nFAKE LINE",), None)
    SingleLineFilter().filter(record)
    assert "\n" not in record.getMessage()


def test_user_identity_and_safe_repr():
    """TC-U-12: session identity includes the token; secrets never appear in repr."""
    user = User(id=7, email="e@x.ac.uk", full_name="N", password_hash="$2b$secret", role="staff",
                session_token="abc123", mfa_secret_enc="token-value")
    assert user.get_id() == "7:abc123"
    text = repr(user)
    assert "$2b$secret" not in text and "abc123" not in text and "token-value" not in text
    assert user.is_staff and not user.is_admin and not user.is_student
    assert not user.is_locked()
