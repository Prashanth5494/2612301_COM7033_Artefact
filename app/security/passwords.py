# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Password hashing and password policy.

Hashing: bcrypt with a random salt for every password (Weeks 5 and 8). bcrypt
is slow on purpose, so a stolen hash is expensive to crack. The work factor
(BCRYPT_ROUNDS) is 12 in production; each +1 doubles the cost.

Policy: current guidance (NIST SP 800-63B, NCSC) prefers long passwords and a
block list of common passwords over forced symbol rules, because forced rules
lead to predictable patterns like "Password1!". So we check:
  * length 12 to 64 characters (bcrypt only reads the first 72 bytes)
  * not a well-known common password
  * does not contain the user's email name or student ID
  * not made of only a few repeated characters
"""

from functools import lru_cache
from importlib import resources

import bcrypt
from flask import current_app

BCRYPT_MAX_BYTES = 72


def hash_password(password: str, rounds: int | None = None) -> str:
    rounds = rounds or current_app.config["BCRYPT_ROUNDS"]
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds)).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    """Constant-time comparison is done inside bcrypt.checkpw."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except (ValueError, TypeError):
        # A damaged hash in the database must never let someone in.
        return False


def dummy_verify(password: str) -> None:
    """Spend the same time as a real check when the email is unknown.

    Without this, "unknown email" answers much faster than "wrong password",
    and an attacker could use the timing to find out which emails have accounts.
    """
    verify_password(password, _dummy_hash(current_app.config["BCRYPT_ROUNDS"]))


@lru_cache(maxsize=4)
def _dummy_hash(rounds: int) -> str:
    return bcrypt.hashpw(b"not-a-real-password-used-for-timing", bcrypt.gensalt(rounds)).decode("ascii")


@lru_cache(maxsize=1)
def _common_passwords() -> frozenset[str]:
    text = resources.files("app.security").joinpath("common_passwords.txt").read_text(encoding="utf-8")
    return frozenset(
        line.strip().lower() for line in text.splitlines() if line.strip() and not line.startswith("#")
    )


def is_common_password(password: str) -> bool:
    return password.strip().lower() in _common_passwords()


def check_password_policy(password: str, email: str | None = None,
                          student_number: str | None = None,
                          min_length: int = 12, max_length: int = 64) -> list[str]:
    """Return a list of problems in plain English. An empty list means the password is acceptable."""
    problems: list[str] = []
    if len(password) < min_length:
        problems.append(f"Use at least {min_length} characters. A short phrase of three or four words works well.")
    if len(password) > max_length or len(password.encode("utf-8")) > BCRYPT_MAX_BYTES:
        problems.append(f"Use no more than {max_length} characters.")
    if is_common_password(password):
        problems.append("This password is too common and easy to guess. Please choose a different one.")
    lowered = password.lower()
    if email:
        local_part = email.split("@", 1)[0].lower()
        if len(local_part) >= 3 and local_part in lowered:
            problems.append("Do not include your email name in the password.")
    if student_number and student_number in password:
        problems.append("Do not include your student ID in the password.")
    if len(set(lowered)) < 5:
        problems.append("Use a less repetitive password with more different characters.")
    return problems
