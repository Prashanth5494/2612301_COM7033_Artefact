# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""STRIDE - Spoofing: pretending to be another user (threats T-01, T-02, T-03, T-15)."""

from datetime import timedelta

import pytest

from app.repositories import audit_repo, users_repo
from app.services.auth_service import GENERIC_LOGIN_ERROR
from app.utils import to_iso, utc_now
from tests.conftest import PASSWORD, get_csrf, login, next_code, post_form

PROTECTED = ["/dashboard", "/student/", "/student/cases/new", "/staff/", "/admin/", "/admin/users",
             "/admin/audit", "/account/", "/account/password"]


@pytest.mark.parametrize("path", PROTECTED)
def test_protected_pages_need_login(client, path):
    """TC-S-01: no credentials, no access (redirect to the login page)."""
    response = client.get(path)
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]


def _wrong_login(client, email):
    return post_form(client, "/auth/login", {"email": email, "password": "Not-The-Password-1"}).get_data(as_text=True)


def test_five_failures_lock_the_account(client, app, world):
    """TC-S-02 / T-01: after 5 wrong passwords even the right password is refused."""
    for _ in range(5):
        assert GENERIC_LOGIN_ERROR in _wrong_login(client, world.student_a.email)
    page = post_form(client, "/auth/login", {"email": world.student_a.email, "password": PASSWORD})
    assert page.status_code == 200 and GENERIC_LOGIN_ERROR in page.get_data(as_text=True)
    with app.app_context():
        user = users_repo.get_by_id(world.student_a.id)
        assert user.is_locked()
        actions = [r["action"] for r in audit_repo.recent(10)]
    assert "ACCOUNT_LOCKED" in actions and "LOGIN_BLOCKED_LOCKED" in actions


def test_same_message_for_unknown_wrong_and_locked(client, app, world):
    """TC-S-03 / T-15: the response does not reveal whether an account exists."""
    unknown = _wrong_login(client, "nobody@student.example.ac.uk")
    wrong = _wrong_login(client, world.student_b.email)
    assert GENERIC_LOGIN_ERROR in unknown and GENERIC_LOGIN_ERROR in wrong
    strip = lambda html: html.split('name="csrf_token" value="')[0]  # noqa: E731 - tokens differ per request
    assert strip(unknown) == strip(wrong)


def test_staff_login_needs_a_valid_totp_code(client, app, world):
    """TC-S-04 / T-02: the password alone is not enough for staff and admins."""
    response = post_form(client, "/auth/login", {"email": world.staff_1.email, "password": PASSWORD})
    assert response.headers["Location"].endswith("/auth/mfa")
    assert client.get("/staff/").status_code == 302  # not logged in yet
    page = post_form(client, "/auth/mfa", {"code": "000000"}).get_data(as_text=True)
    assert "That code was not accepted" in page
    assert client.get("/staff/").status_code == 302
    ok = post_form(client, "/auth/mfa", {"code": next_code(app, world.staff_1)})
    assert ok.headers["Location"].endswith("/dashboard")
    assert client.get("/staff/").status_code == 200


def test_totp_code_cannot_be_replayed(client, app, world):
    """TC-S-05 / T-02: a code seen once (shoulder surfing) cannot be reused."""
    code = next_code(app, world.staff_1)
    post_form(client, "/auth/login", {"email": world.staff_1.email, "password": PASSWORD})
    assert post_form(client, "/auth/mfa", {"code": code}).status_code == 302
    client.post("/auth/logout", data={"csrf_token": get_csrf(client, "/account/")})
    post_form(client, "/auth/login", {"email": world.staff_1.email, "password": PASSWORD})
    page = post_form(client, "/auth/mfa", {"code": code}).get_data(as_text=True)
    assert "That code was not accepted" in page


def test_wrong_mfa_codes_count_towards_lockout(client, app, world):
    """TC-S-04: guessing codes locks the account like guessing passwords."""
    post_form(client, "/auth/login", {"email": world.staff_1.email, "password": PASSWORD})
    for _ in range(5):
        response = post_form(client, "/auth/mfa", {"code": "123456"})
    assert response.headers["Location"].endswith("/auth/login")
    with app.app_context():
        assert users_repo.get_by_id(world.staff_1.id).is_locked()


def test_mfa_step_expires_after_five_minutes(client, app, world):
    """TC-S-04: a half-finished login cannot be resumed much later."""
    post_form(client, "/auth/login", {"email": world.staff_1.email, "password": PASSWORD})
    with client.session_transaction() as sess:
        sess["mfa_started"] = to_iso(utc_now() - timedelta(minutes=6))
    assert client.get("/auth/mfa").headers["Location"].endswith("/auth/login")


def test_session_cookie_flags(tmp_path, app, world):
    """TC-S-06 / T-03: HttpOnly and SameSite always; Secure in production."""
    client = app.test_client()
    response = post_form(client, "/auth/login", {"email": world.student_a.email, "password": PASSWORD})
    cookie = response.headers.get("Set-Cookie", "")
    assert "sscms_session=" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    production = _production_app(tmp_path)
    https = production.test_client().get("/auth/login", base_url="https://localhost")
    assert "Secure" in https.headers.get("Set-Cookie", "")


def _production_app(tmp_path):
    import secrets

    from cryptography.fernet import Fernet

    from app import create_app

    return create_app("production", {
        "SECRET_KEY": secrets.token_hex(32), "FIELD_ENCRYPTION_KEYS": [Fernet.generate_key().decode()],
        "AUDIT_HMAC_KEY": secrets.token_hex(32), "DATA_DIR": str(tmp_path / "pdata"), "LOG_DIR": str(tmp_path / "plogs"),
    })


def test_copied_cookie_is_useless_after_logout(app, world):
    """TC-S-07 / T-03: logout rotates the session token, so a stolen copy of
    the cookie stops working (server-side logout)."""
    victim = app.test_client()
    login(victim, app, world.student_a)
    stolen = victim.get_cookie("sscms_session").value
    victim.post("/auth/logout", data={"csrf_token": get_csrf(victim, "/account/")})
    attacker = app.test_client()
    attacker.set_cookie("sscms_session", stolen)
    response = attacker.get("/student/")
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]


def test_idle_and_absolute_timeouts(client, app, world):
    """TC-S-08 / T-03: 20 minutes idle or 8 hours in total ends the session."""
    login(client, app, world.student_a)
    with client.session_transaction() as sess:
        sess["last_seen"] = to_iso(utc_now() - timedelta(minutes=21))
    response = client.get("/student/")
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]
    assert "inactive for too long" in client.get("/auth/login").get_data(as_text=True)

    login(client, app, world.student_a)
    with client.session_transaction() as sess:
        sess["login_at"] = to_iso(utc_now() - timedelta(hours=9))
    assert client.get("/student/").status_code == 302
    with app.app_context():
        assert "SESSION_EXPIRED" in [r["action"] for r in audit_repo.recent(5)]


def test_session_is_regenerated_at_login(client, app, world):
    """TC-S-09 / T-03 (session fixation): anything planted before login is discarded."""
    client.get("/auth/login")
    with client.session_transaction() as sess:
        sess["planted_by_attacker"] = "yes"
    login(client, app, world.student_a)
    with client.session_transaction() as sess:
        assert "planted_by_attacker" not in sess
        assert sess.get("login_at") and sess.get("_user_id", "").startswith(f"{world.student_a.id}:")


def test_login_ignores_next_parameter(client, app, world):
    """Open redirect: a crafted ?next= link cannot send the user to another site."""
    token = get_csrf(client, "/auth/login")
    response = client.post("/auth/login?next=https://evil.example.com/",
                           data={"csrf_token": token, "email": world.student_a.email, "password": PASSWORD})
    assert response.headers["Location"].endswith("/dashboard")
