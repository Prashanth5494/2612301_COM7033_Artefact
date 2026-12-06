# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Unit tests for TOTP multi-factor authentication (app/security/mfa.py)."""

from app.security import mfa

NOW = 1_800_000_000  # a fixed moment, so the tests do not depend on the clock


def test_new_secret_is_long_and_random():
    """TC-U-05: 32 base32 characters = 160 bits of randomness."""
    first, second = mfa.new_secret(), mfa.new_secret()
    assert len(first) == 32 and first != second


def test_correct_code_is_accepted_and_returns_its_time_step():
    """TC-U-05"""
    secret = mfa.new_secret()
    code = mfa.current_code(secret, NOW)
    assert mfa.verify_code(secret, code, now=NOW) == NOW // 30


def test_code_from_previous_step_is_accepted_for_clock_drift():
    """TC-U-05: one 30-second step either side is allowed."""
    secret = mfa.new_secret()
    old_code = mfa.current_code(secret, NOW - 30)
    assert mfa.verify_code(secret, old_code, now=NOW) == NOW // 30 - 1


def test_code_from_two_minutes_ago_is_rejected():
    """TC-U-05"""
    secret = mfa.new_secret()
    assert mfa.verify_code(secret, mfa.current_code(secret, NOW - 120), now=NOW) is None


def test_wrong_code_is_rejected():
    """TC-U-05"""
    secret = mfa.new_secret()
    right = mfa.current_code(secret, NOW)
    wrong = f"{(int(right) + 1) % 1_000_000:06d}"
    assert mfa.verify_code(secret, wrong, now=NOW) is None


def test_reused_code_is_rejected():
    """TC-U-05 / TC-S-05: replay protection using the last accepted step."""
    secret = mfa.new_secret()
    code = mfa.current_code(secret, NOW)
    step = mfa.verify_code(secret, code, now=NOW)
    assert mfa.verify_code(secret, code, last_timestep=step, now=NOW) is None


def test_badly_formed_codes_are_rejected():
    """TC-U-05"""
    secret = mfa.new_secret()
    for bad in ("", "12345", "1234567", "abcdef", None):
        assert mfa.verify_code(secret, bad, now=NOW) is None


def test_provisioning_uri_and_qr_image():
    """TC-U-05: the QR code is a real PNG holding an otpauth link."""
    secret = mfa.new_secret()
    uri = mfa.provisioning_uri(secret, "priya.nair@staff.example.ac.uk", "SSCMS Student Support")
    assert uri.startswith("otpauth://totp/") and secret in uri
    assert mfa.qr_png(uri)[:8] == b"\x89PNG\r\n\x1a\n"
