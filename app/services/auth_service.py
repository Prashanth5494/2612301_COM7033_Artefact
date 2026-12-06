"""Login, lockout and password change rules.

Threats handled here:
  T-01 password guessing  -> bcrypt check, 5 failures lock the account for 15 minutes
  T-15 account enumeration -> one generic message for every failure, and a
                              dummy bcrypt check when the email is unknown
"""

from dataclasses import dataclass
from datetime import timedelta

from flask import current_app

from ..audit import AuditAction, record_event
from ..db import transaction
from ..repositories import users_repo
from ..security import passwords
from ..security.sessions import start_session
from ..utils import now_iso, to_iso, utc_now

# Shown for wrong email, wrong password, locked and deactivated accounts alike,
# so the page never tells an attacker which accounts exist.
GENERIC_LOGIN_ERROR = (
    "Login failed. Please check your email address and password. "
    "For your security, an account is locked for 15 minutes after 5 failed attempts."
)


def normalise_email(email: str) -> str:
    return (email or "").strip().lower()


@dataclass
class LoginResult:
    ok: bool
    user: object = None


def authenticate(email: str, password: str) -> LoginResult:
    """Check the email and password. Does not start a session by itself."""
    email = normalise_email(email)
    user = users_repo.get_by_email(email)

    if user is None:
        passwords.dummy_verify(password)  # same cost as a real check (timing)
        record_event(AuditAction.LOGIN_FAILED, outcome="failure", actor_label=email, details="unknown account")
        return LoginResult(False)

    if user.is_locked():
        # The password is not even checked while locked, so guessing is pointless.
        passwords.dummy_verify(password)
        record_event(AuditAction.LOGIN_BLOCKED, outcome="denied", user=user, details="account is locked")
        return LoginResult(False)

    if not user.is_active:
        passwords.dummy_verify(password)
        record_event(AuditAction.LOGIN_FAILED, outcome="failure", user=user, details="account deactivated")
        return LoginResult(False)

    if not passwords.verify_password(password, user.password_hash):
        register_failure(user, "wrong password")
        return LoginResult(False)

    return LoginResult(True, user)


def register_failure(user, reason: str, action: str = AuditAction.LOGIN_FAILED) -> bool:
    """Count one failed attempt (password, MFA code or current password) and
    lock the account if the limit is reached. Returns True if it is now locked."""
    max_attempts = current_app.config["MAX_FAILED_LOGINS"]
    lock_until = to_iso(utc_now() + timedelta(minutes=current_app.config["LOCKOUT_MINUTES"]))
    with transaction("users"):
        count, locked = users_repo.record_failed_login(user.id, max_attempts, lock_until, now_iso())
    record_event(action, outcome="failure", user=user, details=f"{reason}; attempt {count}")
    if locked:
        record_event(AuditAction.ACCOUNT_LOCKED, outcome="denied", user=user,
                     details=f"locked for {current_app.config['LOCKOUT_MINUTES']} minutes")
        current_app.logger.warning("Account %s locked after repeated failures", user.id)
    return locked


def complete_login(user) -> None:
    """Called only after every factor has been checked."""
    with transaction("users"):
        users_repo.record_successful_login(user.id, now_iso())
    start_session(user)
    record_event(AuditAction.LOGIN_SUCCESS, user=user)


def mfa_required(user) -> bool:
    """Staff and admins must use MFA. Students may switch it on themselves."""
    return user.role in current_app.config["MFA_REQUIRED_ROLES"] or bool(user.mfa_enabled)


def change_password(user, current_password: str, new_password: str) -> bool:
    """Change a user's own password. Returns False if the current password is wrong.

    A wrong current password counts towards the lockout, so someone who has
    taken over an open session cannot use this form to guess the password.
    """
    if not passwords.verify_password(current_password, user.password_hash):
        register_failure(user, "wrong current password", AuditAction.PASSWORD_CHANGED)
        return False
    with transaction("users"):
        # update_password also rotates the session token (ends other sessions).
        users_repo.update_password(user.id, passwords.hash_password(new_password), False, now_iso())
    record_event(AuditAction.PASSWORD_CHANGED, user=user)
    return True
