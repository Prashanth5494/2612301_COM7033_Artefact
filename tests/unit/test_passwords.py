# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Unit tests for password hashing and the password policy (app/security/passwords.py)."""

from app.security.passwords import (
    check_password_policy,
    dummy_verify,
    hash_password,
    is_common_password,
    verify_password,
)

GOOD = "Blue-Kettle-Rain-42"


def test_hash_is_bcrypt_and_not_plain_text(app_ctx):
    """TC-U-03: the stored value is a bcrypt hash, never the password itself."""
    hashed = hash_password(GOOD)
    assert hashed.startswith("$2b$")
    assert GOOD not in hashed


def test_same_password_gets_different_salts(app_ctx):
    """TC-U-03: a random salt means equal passwords do not give equal hashes."""
    assert hash_password(GOOD) != hash_password(GOOD)


def test_verify_accepts_right_and_rejects_wrong_password(app_ctx):
    """TC-U-03"""
    hashed = hash_password(GOOD)
    assert verify_password(GOOD, hashed) is True
    assert verify_password("Blue-Kettle-Rain-43", hashed) is False


def test_verify_with_damaged_hash_returns_false(app_ctx):
    """TC-U-03: a corrupted hash must fail closed (no login), not crash."""
    assert verify_password(GOOD, "not-a-bcrypt-hash") is False
    assert verify_password(GOOD, "") is False


def test_work_factor_is_taken_from_config(app_ctx):
    """TC-U-03: production uses 12 rounds; the test config uses 4 for speed."""
    assert hash_password(GOOD, rounds=12).startswith("$2b$12$")
    assert hash_password(GOOD).startswith("$2b$04$")


def test_dummy_verify_runs_without_error(app_ctx):
    """TC-U-03: the timing-equaliser for unknown emails works."""
    assert dummy_verify("anything at all") is None


def test_good_password_passes_policy():
    """TC-U-04"""
    assert check_password_policy(GOOD, email="asha.verma@student.example.ac.uk", student_number="2400101") == []


def test_short_password_is_rejected():
    """TC-U-04"""
    problems = check_password_policy("Short1!")
    assert any("at least 12" in p for p in problems)


def test_too_long_password_is_rejected():
    """TC-U-04: bcrypt ignores bytes after 72, so very long passwords are refused."""
    problems = check_password_policy("x" * 30 + "Long-Phrase-" * 4)
    assert any("no more than 64" in p for p in problems)


def test_multibyte_password_over_72_bytes_is_rejected():
    """TC-U-04: 40 characters of 3 bytes each is 120 bytes, over the bcrypt limit."""
    problems = check_password_policy("न" * 20 + "abcdefghij" * 2)
    assert any("no more than 64" in p for p in problems)


def test_common_password_is_rejected():
    """TC-U-04: case does not matter for the block list."""
    assert is_common_password("Password1234")
    assert any("too common" in p for p in check_password_policy("QwertyUiop123"))


def test_password_containing_email_name_is_rejected():
    """TC-U-04"""
    problems = check_password_policy("asha.verma-2026-ok", email="asha.verma@student.example.ac.uk")
    assert any("email name" in p for p in problems)


def test_password_containing_student_id_is_rejected():
    """TC-U-04"""
    problems = check_password_policy("Kettle-2400101-Rain", student_number="2400101")
    assert any("student ID" in p for p in problems)


def test_repetitive_password_is_rejected():
    """TC-U-04"""
    problems = check_password_policy("abababababab")
    assert any("repetitive" in p for p in problems)
