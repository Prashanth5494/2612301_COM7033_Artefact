# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Integration tests: registration, login, MFA, logout, password change and data export."""

import json
import os
import sqlite3

from app.db import database_path
from app.repositories import users_repo
from tests.conftest import NOTE_TEXT, PASSWORD, create_user, get_csrf, login, post_form

REGISTRATION = {
    "full_name": "Emily Clarke", "student_number": "2400103", "course": "MA Education",
    "email": "emily.clarke@student.example.ac.uk", "password": PASSWORD, "confirm_password": PASSWORD,
    "privacy_ack": "y",
}


def test_register_then_login_reaches_student_dashboard(client, app):
    """TC-I-01"""
    response = post_form(client, "/auth/register", REGISTRATION)
    assert response.status_code == 302 and response.headers["Location"].endswith("/auth/login")
    page = post_form(client, "/auth/login", {"email": REGISTRATION["email"], "password": PASSWORD},
                     follow_redirects=True)
    text = page.get_data(as_text=True)
    assert "My support requests" in text and "Emily Clarke" in text
    with app.app_context():
        user = users_repo.get_by_email(REGISTRATION["email"])
        assert user.role == "student" and user.student_number == "2400103" and user.last_login_at


def test_three_separate_database_files(app, world):
    """TC-I-02: accounts, cases and audit data live in separate SQLite files in WAL mode."""
    for name in ("users", "cases", "audit"):
        path = database_path(app, name)
        assert os.path.exists(path)
        conn = sqlite3.connect(path)
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        conn.close()
    users = sqlite3.connect(database_path(app, "users"))
    tables = {r[0] for r in users.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    users.close()
    assert "support_cases" not in tables and "audit_log" not in tables


def test_duplicate_registration_gives_neutral_message(client, app):
    """TC-I-03: same message whether the email or the student ID is taken."""
    post_form(client, "/auth/register", REGISTRATION)
    for change in ({"student_number": "2400199"}, {"email": "other@student.example.ac.uk"}):
        page = post_form(client, "/auth/register", {**REGISTRATION, **change}).get_data(as_text=True)
        assert "We could not create an account with these details" in page


def test_staff_first_login_requires_mfa_setup(client, app):
    """TC-I-04: a new staff account must set up TOTP before reaching any page."""
    person = create_user(app, "new.staff@staff.example.ac.uk", "staff", "New Staff", with_mfa=False)
    response = post_form(client, "/auth/login", {"email": person.email, "password": PASSWORD})
    assert response.headers["Location"].endswith("/auth/mfa/setup")
    assert client.get("/staff/").status_code == 302  # still not logged in
    setup_page = client.get("/auth/mfa/setup").get_data(as_text=True)
    qr = client.get("/auth/mfa/qr.png")
    assert qr.status_code == 200 and qr.mimetype == "image/png" and qr.headers["Cache-Control"] == "no-store"
    import re

    from app.security import mfa

    secret = re.search(r'class="secret-box">([A-Z2-7]+)<', setup_page).group(1)
    done = post_form(client, "/auth/mfa/setup", {"code": mfa.current_code(secret)})
    assert done.headers["Location"].endswith("/dashboard")
    assert client.get("/staff/").status_code == 200
    with app.app_context():
        assert users_repo.get_by_id(person.id).mfa_enabled == 1


def test_logout_ends_the_session(client, app, world):
    """TC-I-05"""
    login(client, app, world.student_a)
    assert client.get("/student/").status_code == 200
    token = get_csrf(client, "/student/")
    response = client.post("/auth/logout", data={"csrf_token": token})
    assert response.headers["Location"].endswith("/auth/login")
    assert client.get("/student/").status_code == 302


def test_logout_requires_post(client, app, world):
    """TC-I-05: a link or image on another site cannot log the user out."""
    login(client, app, world.student_a)
    assert client.get("/auth/logout").status_code == 405


def test_change_password_and_forced_change(client, app):
    """TC-I-06: temporary passwords must be changed before anything else."""
    person = create_user(app, "temp@student.example.ac.uk", "student", "Temp User", must_change=True)
    login(client, app, person)
    blocked = client.get("/student/")
    assert blocked.status_code == 302 and blocked.headers["Location"].endswith("/account/password")
    new = "Green-Lantern-Sky-77"
    response = post_form(client, "/account/password",
                         {"current_password": PASSWORD, "new_password": new, "confirm_password": new})
    assert response.headers["Location"].endswith("/account/")
    assert client.get("/student/").status_code == 200
    with app.app_context():
        assert users_repo.get_by_id(person.id).must_change_password == 0


def test_change_password_rejects_wrong_current_password(client, app, world):
    """TC-I-06"""
    login(client, app, world.student_a)
    page = post_form(client, "/account/password", {"current_password": "Wrong-Password-000",
                                                   "new_password": "Green-Lantern-Sky-77",
                                                   "confirm_password": "Green-Lantern-Sky-77"})
    assert "Your current password is not correct" in page.get_data(as_text=True)


def test_student_can_switch_on_mfa(client, app, world):
    """TC-I-06: optional two-step login for students."""
    import re

    from app.security import mfa

    login(client, app, world.student_a)
    page = client.get("/account/mfa").get_data(as_text=True)
    secret = re.search(r'class="secret-box">([A-Z2-7]+)<', page).group(1)
    response = post_form(client, "/account/mfa", {"code": mfa.current_code(secret)})
    assert response.headers["Location"].endswith("/account/")
    with app.app_context():
        assert users_repo.get_by_id(world.student_a.id).mfa_enabled == 1


def test_data_export_contains_own_data_but_no_staff_notes(client, app, world):
    """TC-I-14: right of access (UK GDPR Article 15)."""
    login(client, app, world.student_a)
    token = get_csrf(client, "/account/")
    response = client.post("/account/export", data={"csrf_token": token})
    assert response.status_code == 200
    assert response.headers["Content-Disposition"].startswith("attachment;")
    assert response.headers["Cache-Control"] == "no-store"
    data = json.loads(response.get_data(as_text=True))
    assert data["account"]["student_id"] == "2400101"
    assert [c["title"] for c in data["support_requests"]] == ["Exam stress"]
    assert NOTE_TEXT not in response.get_data(as_text=True)
    assert "password" not in json.dumps(data["account"]).lower()
