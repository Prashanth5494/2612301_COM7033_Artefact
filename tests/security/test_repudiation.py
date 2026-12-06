# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""STRIDE - Repudiation: users denying what they did (T-08)."""

from app.repositories import audit_repo
from tests.conftest import NOTE_TEXT, PASSWORD, get_csrf, login, post_form


def _entries(app):
    with app.app_context():
        return [dict(r) for r in audit_repo.all_in_order()]


def test_key_actions_are_recorded_with_who_what_when(client, app, world):
    """TC-S-17: every important action leaves an attributable audit entry."""
    login(client, app, world.staff_1)
    base = f"/staff/cases/{world.case_a}"
    post_form(client, base, {"status": "Awaiting Student"}, action=base + "/status")
    client.post("/auth/logout", data={"csrf_token": get_csrf(client, "/account/")})
    post_form(client, "/auth/login", {"email": world.student_b.email, "password": "Wrong-Password-12"})

    entries = _entries(app)
    by_action = {}
    for e in entries:
        by_action.setdefault(e["action"], []).append(e)
    for action in ("CASE_CREATED", "CASE_ASSIGNED", "CASE_NOTE_ADDED", "LOGIN_SUCCESS", "CASE_VIEWED",
                   "CASE_STATUS_CHANGED", "LOGOUT", "LOGIN_FAILED"):
        assert action in by_action, action
    status = by_action["CASE_STATUS_CHANGED"][-1]
    assert status["actor_user_id"] == world.staff_1.id and status["actor_role"] == "staff"
    assert status["target_type"] == "case" and status["target_id"] == str(world.case_a)
    assert status["outcome"] == "success" and status["ip_address"] == "127.0.0.1"
    assert status["occurred_at"].endswith("+00:00")
    failed = by_action["LOGIN_FAILED"][-1]
    assert failed["actor_label"] == world.student_b.email and failed["outcome"] == "failure"


def test_audit_entries_never_hold_secrets_or_case_text(client, app, world):
    """TC-S-17 / SR-09: data minimisation in the audit log."""
    login(client, app, world.student_a)
    text = " ".join(str(v) for e in _entries(app) for v in e.values())
    for secret in (PASSWORD, NOTE_TEXT, "I am finding it hard to sleep", "Exam stress"):
        assert secret not in text


def test_denied_access_is_recorded(client, app, world):
    """TC-S-17: failed attempts are evidence too."""
    login(client, app, world.student_b)
    client.get(f"/student/cases/{world.case_a}")
    denied = [e for e in _entries(app) if e["action"] == "ACCESS_DENIED"]
    assert denied and denied[-1]["actor_user_id"] == world.student_b.id and denied[-1]["outcome"] == "denied"
