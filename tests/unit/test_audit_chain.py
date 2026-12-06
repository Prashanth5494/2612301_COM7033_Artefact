# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Unit tests for the tamper-evident audit log (app/audit.py)."""

import sqlite3

import pytest

from app.audit import AuditAction, compute_entry_hash, record_event, verify_chain
from app.db import database_path, get_db
from app.repositories import audit_repo


def _raw(app):
    """Open audit.db directly, the way an attacker with file access could."""
    return sqlite3.connect(database_path(app, "audit"), isolation_level=None)


def test_empty_log_verifies(app_ctx):
    """TC-U-09"""
    result = verify_chain()
    assert result.ok and result.checked == 0


def test_entries_form_a_valid_chain(app_ctx):
    """TC-U-09: each entry points to the hash of the one before it."""
    for i in range(5):
        record_event(AuditAction.CASE_VIEWED, target_type="case", target_id=i)
    rows = audit_repo.all_in_order()
    assert rows[0]["prev_hash"] == audit_repo.GENESIS_HASH
    for before, after in zip(rows, rows[1:]):
        assert after["prev_hash"] == before["entry_hash"]
    result = verify_chain()
    assert result.ok and result.checked == 5


def test_hash_depends_on_the_secret_key(app_ctx):
    """TC-U-09: without the key nobody can produce a matching hash."""
    record_event(AuditAction.LOGIN_FAILED, outcome="failure", actor_label="x@example.ac.uk")
    row = audit_repo.all_in_order()[0]
    assert compute_entry_hash(app_ctx.config["AUDIT_HMAC_KEY"], row["prev_hash"], row) == row["entry_hash"]
    assert compute_entry_hash("a-different-key-of-enough-length!!", row["prev_hash"], row) != row["entry_hash"]


def test_edited_entry_is_detected(app_ctx):
    """TC-U-09: an attacker drops the trigger and edits a row; verification finds it."""
    for i in range(4):
        record_event(AuditAction.CASE_VIEWED, target_type="case", target_id=i)
    conn = _raw(app_ctx)
    conn.execute("DROP TRIGGER audit_log_no_update")
    conn.execute("UPDATE audit_log SET actor_label = 'someone-else@example.ac.uk' WHERE id = 2")
    conn.close()
    result = verify_chain()
    assert not result.ok
    assert result.first_bad_id == 2


def test_deleted_entry_is_detected(app_ctx):
    """TC-U-09: removing an entry from the middle breaks the chain."""
    for i in range(4):
        record_event(AuditAction.CASE_VIEWED, target_type="case", target_id=i)
    conn = _raw(app_ctx)
    conn.execute("DROP TRIGGER audit_log_no_delete")
    conn.execute("DELETE FROM audit_log WHERE id = 2")
    conn.close()
    result = verify_chain()
    assert not result.ok
    assert result.first_bad_id == 3


def test_details_are_trimmed_and_kept_on_one_line(app_ctx):
    """Log injection: line breaks in user-controlled text are removed."""
    record_event(AuditAction.LOGIN_FAILED, outcome="failure",
                 actor_label="evil@example.ac.uk\nFAKE ENTRY", details="x" * 1000)
    row = audit_repo.all_in_order()[0]
    assert "\n" not in row["actor_label"]
    assert len(row["details"]) == 300


def test_unknown_outcome_is_refused(app_ctx):
    """TC-U-09: only success, failure or denied can be recorded."""
    with pytest.raises(ValueError):
        record_event(AuditAction.LOGIN_FAILED, outcome="maybe")


def test_audit_connection_is_separate_database(app_ctx):
    """The audit log lives in its own database file (data segregation)."""
    tables = {r[0] for r in get_db("audit").execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "audit_log" in tables
    assert "users" not in tables and "support_cases" not in tables
