# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Login, MFA, lockout and password change rules.

Threats handled here:
  T-01 password guessing  -> bcrypt check, 5 failures lock the account for 15 minutes
  T-02 stolen password    -> TOTP second factor for staff and admins
  T-15 account enumeration -> one generic message for every failure, and a
                              dummy bcrypt check when the email is unknown
"""

from dataclasses import dataclass
from datetime import timedelta

from flask import current_app, session

from ..audit import AuditAction, record_event
from ..db import transaction
from ..repositories import users_repo
from ..security import mfa, passwords
from ..security.crypto import decrypt_text, encrypt_text
from ..security.sessions import start_session
from ..utils import now_iso, parse_iso, to_iso, utc_now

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


# ---------------------------------------------------------------- MFA

def begin_mfa(user) -> None:
    """The password was right; remember who is half-way through logging in.

    The session is cleared first and holds only the user id and a start time.
    The user is NOT logged in yet, so no protected page can be opened.
    """
    session.clear()
    session["mfa_user_id"] = user.id
    session["mfa_started"] = now_iso()


def pending_mfa_user():
    """The user waiting for the MFA step, or None if there is none or it expired."""
    user_id = session.get("mfa_user_id")
    started = parse_iso(session.get("mfa_started"))
    if not user_id or started is None:
        return None
    if utc_now() - started > timedelta(seconds=current_app.config["MFA_PENDING_SECONDS"]):
        session.pop("mfa_user_id", None)
        session.pop("mfa_started", None)
        return None
    user = users_repo.get_by_id(user_id)
    if user is None or not user.is_active or user.is_locked():
        return None
    return user


def get_or_create_mfa_secret(user) -> str:
    """Return the user's secret for set-up, creating and storing one if needed.

    The secret is stored encrypted. MFA stays switched off until the user has
    proved, with one correct code, that their app is set up properly.
    """
    if user.mfa_secret_enc and not user.mfa_enabled:
        return decrypt_text(user.mfa_secret_enc)
    secret = mfa.new_secret()
    with transaction("users"):
        users_repo.store_mfa_secret(user.id, encrypt_text(secret), now_iso())
    return secret


def confirm_mfa_setup(user, code: str) -> bool:
    fresh = users_repo.get_by_id(user.id)
    if not fresh.mfa_secret_enc:
        return False
    step = mfa.verify_code(decrypt_text(fresh.mfa_secret_enc), code)
    if step is None:
        record_event(AuditAction.MFA_FAILED, outcome="failure", user=fresh, details="set-up code wrong")
        return False
    with transaction("users"):
        users_repo.enable_mfa(fresh.id, step, now_iso())
    record_event(AuditAction.MFA_ENABLED, user=fresh)
    return True


def verify_mfa_login(user, code: str) -> bool:
    """Check a login code. Wrong codes count towards the account lockout."""
    fresh = users_repo.get_by_id(user.id)
    step = None
    if fresh.mfa_enabled and fresh.mfa_secret_enc:
        step = mfa.verify_code(decrypt_text(fresh.mfa_secret_enc), code, fresh.mfa_last_timestep)
    if step is None:
        register_failure(fresh, "wrong or reused MFA code", AuditAction.MFA_FAILED)
        return False
    with transaction("users"):
        users_repo.set_mfa_timestep(fresh.id, step)
    return True
