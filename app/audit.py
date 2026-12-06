# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Tamper-evident audit log (who did what, when, and the result).

The scenario says the current process has "poor auditing". Every important
action in the system calls record_event(), which appends one row to the
separate audit database.

How tampering is detected:
  entry_hash = HMAC-SHA256(AUDIT_HMAC_KEY, prev_hash + canonical JSON of the row)
Each row includes the hash of the row before it, so the rows form a chain.
If someone edits, inserts or deletes a row in the middle, every hash after
that point stops matching. Because the HMAC key is kept outside the database
(in the environment), an attacker who can open audit.db still cannot rebuild a
valid chain. verify_chain() recomputes the whole chain to check it.

What is NOT stored: passwords, MFA codes and case text (data minimisation).
"""

import hashlib
import hmac
import json
from dataclasses import dataclass

from flask import current_app, has_request_context, request
from flask_login import current_user

from .db import transaction
from .repositories import audit_repo
from .utils import now_iso


class AuditAction:
    """Names of audited events, kept in one place so they stay consistent."""

    REGISTER = "REGISTER"
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILED = "LOGIN_FAILED"
    LOGIN_BLOCKED = "LOGIN_BLOCKED_LOCKED"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    LOGOUT = "LOGOUT"
    SESSION_EXPIRED = "SESSION_EXPIRED"
    MFA_ENABLED = "MFA_ENABLED"
    MFA_FAILED = "MFA_FAILED"
    MFA_RESET = "MFA_RESET"
    # Bandit B105 false positive: these are event names, not passwords.
    PASSWORD_CHANGED = "PASSWORD_CHANGED"  # nosec B105
    CASE_CREATED = "CASE_CREATED"
    CASE_VIEWED = "CASE_VIEWED"
    CASE_STATUS_CHANGED = "CASE_STATUS_CHANGED"
    CASE_UPDATE_ADDED = "CASE_UPDATE_ADDED"
    CASE_NOTE_ADDED = "CASE_NOTE_ADDED"
    CASE_ASSIGNED = "CASE_ASSIGNED"
    CASE_ARCHIVED = "CASE_ARCHIVED"
    CASE_PURGED = "CASE_PURGED"
    ACCESS_DENIED = "ACCESS_DENIED"
    USER_CREATED = "USER_CREATED"
    ROLE_CHANGED = "ROLE_CHANGED"
    USER_DEACTIVATED = "USER_DEACTIVATED"
    USER_ACTIVATED = "USER_ACTIVATED"
    USER_UNLOCKED = "USER_UNLOCKED"
    PASSWORD_RESET = "PASSWORD_RESET"  # nosec B105
    DATA_EXPORTED = "DATA_EXPORTED"
    AUDIT_VIEWED = "AUDIT_VIEWED"
    AUDIT_VERIFIED = "AUDIT_VERIFIED"
    CSRF_REJECTED = "CSRF_REJECTED"
    RATE_LIMITED = "RATE_LIMITED"
    KEYS_ROTATED = "ENCRYPTION_KEYS_ROTATED"


# Columns covered by the HMAC. The order does not matter because the JSON is
# written with sorted keys, which gives the same text every time.
HASHED_FIELDS = (
    "occurred_at", "actor_user_id", "actor_role", "actor_label", "action",
    "target_type", "target_id", "outcome", "ip_address", "details",
)

OUTCOMES = ("success", "failure", "denied")
MAX_DETAILS = 300


def _canonical(entry) -> str:
    data = {name: entry[name] for name in HASHED_FIELDS}
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_entry_hash(key: str, prev_hash: str, entry) -> str:
    message = (prev_hash + _canonical(entry)).encode("utf-8")
    return hmac.new(key.encode("utf-8"), message, hashlib.sha256).hexdigest()


def _clean(text: str | None, limit: int) -> str | None:
    """Keep stored text short and on one line."""
    if text is None:
        return None
    text = str(text).replace("\r", " ").replace("\n", " ").strip()
    return text[:limit] if text else None


def record_event(action: str, outcome: str = "success", target_type: str | None = None,
                 target_id=None, details: str | None = None, user=None,
                 actor_label: str | None = None) -> None:
    """Append one audit entry. Call it after the action has happened.

    `user` defaults to the logged-in user. For a failed login nobody is logged
    in, so the email that was tried is passed as `actor_label` instead.
    """
    if outcome not in OUTCOMES:
        raise ValueError(f"Unknown audit outcome: {outcome}")

    if user is None and has_request_context() and current_user.is_authenticated:
        user = current_user
    ip_address = request.remote_addr if has_request_context() else "cli"

    entry = {
        "occurred_at": now_iso(),
        "actor_user_id": getattr(user, "id", None),
        "actor_role": getattr(user, "role", None),
        "actor_label": _clean(actor_label or getattr(user, "email", None), 254),
        "action": action,
        "target_type": _clean(target_type, 40),
        "target_id": _clean(target_id, 40),
        "outcome": outcome,
        "ip_address": _clean(ip_address, 64),
        "details": _clean(details, MAX_DETAILS),
    }

    key = current_app.config["AUDIT_HMAC_KEY"]
    # BEGIN IMMEDIATE (inside transaction) locks the audit database, so two
    # requests cannot both read the same "last hash" and fork the chain.
    with transaction("audit"):
        entry["prev_hash"] = audit_repo.last_hash()
        entry["entry_hash"] = compute_entry_hash(key, entry["prev_hash"], entry)
        audit_repo.insert_entry(entry)

    # A short copy goes to the application log for monitoring tools. No details.
    current_app.logger.info(
        "audit action=%s outcome=%s actor=%s target=%s:%s",
        action, outcome, entry["actor_user_id"], entry["target_type"], entry["target_id"],
    )


@dataclass
class ChainResult:
    ok: bool
    checked: int
    first_bad_id: int | None = None
    reason: str | None = None


def verify_chain() -> ChainResult:
    """Recompute every hash from the first entry to the last."""
    key = current_app.config["AUDIT_HMAC_KEY"]
    expected_prev = audit_repo.GENESIS_HASH
    checked = 0
    for row in audit_repo.all_in_order():
        if row["prev_hash"] != expected_prev:
            return ChainResult(False, checked, row["id"], "an entry before this one was removed or changed")
        if not hmac.compare_digest(compute_entry_hash(key, row["prev_hash"], row), row["entry_hash"]):
            return ChainResult(False, checked, row["id"], "this entry was changed after it was written")
        expected_prev = row["entry_hash"]
        checked += 1
    return ChainResult(True, checked)
