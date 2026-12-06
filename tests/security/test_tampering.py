# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""STRIDE - Tampering: changing data or requests without permission (T-04 to T-07, T-09)."""

import sqlite3

import pytest

from app.db import database_path
from app.repositories import audit_repo, cases_repo, users_repo
from tests.conftest import PASSWORD, get_csrf, login, post_form


@pytest.mark.parametrize("path,data", [
    ("/auth/login", {"email": "x@student.example.ac.uk", "password": "whatever-123"}),
    ("/auth/register", {"full_name": "No Token"}),
])
def test_post_without_csrf_token_is_rejected(client, app, path, data):
    """TC-S-10 / T-04"""
    response = client.post(path, data=data)
    assert response.status_code == 400
    assert "Form expired or invalid" in response.get_data(as_text=True)
    with app.app_context():
        assert audit_repo.recent(1)[0]["action"] == "CSRF_REJECTED"


def test_logged_in_actions_need_a_valid_token(client, app, world):
    """TC-S-10 / T-04: a forged form from another site cannot change a case."""
    login(client, app, world.staff_1)
    base = f"/staff/cases/{world.case_a}"
    assert client.post(base + "/status", data={"status": "Closed"}).status_code == 400
    assert client.post(base + "/status", data={"csrf_token": "forged", "status": "Closed"}).status_code == 400
    with app.app_context():
        assert cases_repo.get_case(world.case_a)["status"] == "In Progress"


@pytest.mark.parametrize("payload", ["' OR '1'='1", "admin@x.ac.uk'--", "\" OR 1=1; DROP TABLE users;--",
                                     "' UNION SELECT password_hash FROM users--"])
def test_sql_injection_in_login_does_nothing(client, app, world, payload):
    """TC-S-11 / T-05: parameterised queries treat input as data only."""
    page = post_form(client, "/auth/login", {"email": payload, "password": payload})
    assert page.status_code == 200 and "Login failed" in page.get_data(as_text=True)
    with app.app_context():
        assert users_repo.get_by_email(world.student_a.email) is not None  # table still there


def test_sql_injection_in_admin_filters(client, app, world):
    """TC-S-11 / T-05"""
    login(client, app, world.admin)
    for query in ("status=New'--", "category=Other' OR 1=1--", "reference=SR-2026-00001' OR '1'='1",
                  "student_number=1' OR '1'='1", "assigned=1 OR 1=1"):
        response = client.get(f"/admin/cases?{query}")
        assert response.status_code == 200
    audit = client.get("/admin/audit?actor=%25' OR '1'='1")
    assert audit.status_code == 200


def test_invalid_status_transition_is_refused(client, app, world):
    """TC-S-13 / T-06: New is not allowed after In Progress, whatever the browser sends."""
    login(client, app, world.staff_1)
    base = f"/staff/cases/{world.case_a}"
    response = post_form(client, base, {"status": "New"}, action=base + "/status")
    assert response.status_code == 400
    with app.app_context():
        assert cases_repo.get_case(world.case_a)["status"] == "In Progress"


def test_assigning_to_a_made_up_staff_id_is_refused(client, app, world):
    """TC-S-13 / T-06"""
    login(client, app, world.admin)
    response = post_form(client, f"/admin/cases/{world.case_b}", {"staff_id": "99999"},
                         action=f"/admin/cases/{world.case_b}/assign")
    assert response.status_code == 400
    with app.app_context():
        assert cases_repo.get_case(world.case_b)["assigned_staff_id"] is None


def test_tampered_ciphertext_is_detected_not_shown(client, app, world):
    """TC-S-14 / T-07 and TC-S-22: an edited encrypted value fails the HMAC check;
    the user gets a generic error page and no technical details."""
    conn = sqlite3.connect(database_path(app, "cases"))
    token = conn.execute("SELECT description_enc FROM support_cases WHERE id = ?", (world.case_a,)).fetchone()[0]
    flipped = token[:40] + ("A" if token[40] != "A" else "B") + token[41:]
    conn.execute("UPDATE support_cases SET description_enc = ? WHERE id = ?", (flipped, world.case_a))
    conn.commit()
    conn.close()
    login(client, app, world.student_a)
    response = client.get(f"/student/cases/{world.case_a}")
    body = response.get_data(as_text=True)
    assert response.status_code == 500 and "Something went wrong" in body
    for leak in ("Traceback", "DecryptionError", "InvalidToken", "site-packages", ".py"):
        assert leak not in body


def test_audit_log_cannot_be_updated_or_deleted(app, world):
    """TC-S-15 / T-09: append-only triggers."""
    conn = sqlite3.connect(database_path(app, "audit"))
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute("UPDATE audit_log SET outcome = 'success' WHERE id = 1")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        conn.execute("DELETE FROM audit_log")
    conn.close()


def test_integrity_check_reports_tampering_to_admin(client, app, world):
    """TC-S-16 / T-09: after someone bypasses the triggers, the admin is warned."""
    conn = sqlite3.connect(database_path(app, "audit"))
    conn.execute("DROP TRIGGER audit_log_no_update")
    conn.execute("UPDATE audit_log SET actor_label = 'innocent@example.ac.uk' WHERE id = 2")
    conn.commit()
    conn.close()
    login(client, app, world.admin)
    page = post_form(client, "/admin/audit", {}, action="/admin/audit/verify", follow_redirects=True)
    assert "the audit log has been altered at entry 2" in page.get_data(as_text=True)


def test_password_change_form_needs_csrf(client, app, world):
    """TC-S-10"""
    login(client, app, world.student_a)
    response = client.post("/account/password", data={"current_password": PASSWORD,
                                                       "new_password": "Green-Lantern-Sky-77",
                                                       "confirm_password": "Green-Lantern-Sky-77"})
    assert response.status_code == 400
    assert get_csrf(client, "/account/password")
