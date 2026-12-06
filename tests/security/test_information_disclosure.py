# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""STRIDE - Information disclosure (T-10 to T-14, T-16, T-17)."""

import glob
import os
import secrets

from cryptography.fernet import Fernet

from app import create_app
from app.db import database_path
from app.repositories import audit_repo, users_repo
from tests.conftest import NOTE_TEXT, PASSWORD, get_csrf, login, post_form


def test_student_cannot_open_another_students_case(client, app, world):
    """TC-S-18 / T-10 (IDOR): changing the number in the URL gives 403."""
    login(client, app, world.student_b)
    assert client.get(f"/student/cases/{world.case_a}").status_code == 403
    csrf = get_csrf(client, "/student/")
    assert client.post(f"/student/cases/{world.case_a}/reply", data={"csrf_token": csrf, "body": "hello there"}).status_code == 403
    with app.app_context():
        assert audit_repo.recent(1)[0]["action"] == "ACCESS_DENIED"


def test_staff_cannot_open_cases_of_colleagues(client, app, world):
    """TC-S-18 / T-10"""
    login(client, app, world.staff_2)
    assert client.get(f"/staff/cases/{world.case_a}").status_code == 403


def test_students_never_see_internal_notes(client, app, world):
    """TC-S-19 / T-11: not the note text, not the notes panel, not even the event."""
    login(client, app, world.student_a)
    page = client.get(f"/student/cases/{world.case_a}").get_data(as_text=True)
    assert NOTE_TEXT not in page
    assert "Internal staff notes" not in page and "Internal note added" not in page


def test_sensitive_text_is_not_stored_in_plain_text(client, app, world):
    """TC-S-20 / T-12: read the raw database files (and WAL files) like a thief would."""
    login(client, app, world.student_a)
    post_form(client, f"/student/cases/{world.case_a}", {"body": "My bank sent a final warning letter"},
              action=f"/student/cases/{world.case_a}/reply")
    blob = b""
    for path in glob.glob(database_path(app, "cases") + "*"):
        with open(path, "rb") as handle:
            blob += handle.read()
    for plain in ("I am finding it hard to sleep", "Exam stress", NOTE_TEXT, "final warning letter"):
        assert plain.encode() not in blob


def test_passwords_are_bcrypt_hashes(app, world):
    """TC-S-32: the users table holds hashes only."""
    with open(database_path(app, "users"), "rb") as handle:
        raw = handle.read()
    assert PASSWORD.encode() not in raw
    with app.app_context():
        assert users_repo.get_by_id(world.student_a.id).password_hash.startswith("$2b$")


def test_script_in_user_text_is_shown_as_text(client, app, world):
    """TC-S-21 / T-13: stored XSS payloads are escaped on every page."""
    payload = '<script>alert("x")</script><img src=x onerror=alert(1)>'
    login(client, app, world.student_a)
    post_form(client, "/student/cases/new", {"category": "Other", "title": payload,
                                             "description": "Description with " + payload, "privacy_ack": "y"})
    for page in (client.get("/student/").get_data(as_text=True),):
        assert "<script>alert" not in page and "&lt;script&gt;" in page
    admin = app.test_client()
    login(admin, app, world.admin)
    listing = admin.get("/admin/cases").get_data(as_text=True)
    assert "<script>alert" not in listing and "<img src=x" not in listing


def test_security_headers_on_every_response(client, app, world):
    """TC-S-23 / T-13, T-17: CSP, framing, sniffing, referrer and permissions."""
    for response in (client.get("/"), client.get("/auth/login"), client.get("/missing-page")):
        csp = response.headers["Content-Security-Policy"]
        for directive in ("default-src 'self'", "script-src 'self'", "style-src 'self'", "object-src 'none'",
                          "frame-ancestors 'none'", "form-action 'self'", "base-uri 'none'"):
            assert directive in csp
        assert "unsafe-inline" not in csp
        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "camera=()" in response.headers["Permissions-Policy"]
        assert response.headers["X-Robots-Tag"] == "noindex, nofollow"
    login(client, app, world.student_a)
    assert client.get("/student/").headers["Cache-Control"] == "no-store"


def test_templates_have_no_inline_scripts():
    """TC-S-23: keeps the strict CSP working (no inline <script> or on* handlers)."""
    root = os.path.join(os.path.dirname(__file__), "..", "..", "app", "templates")
    for path in glob.glob(os.path.join(root, "**", "*.html"), recursive=True):
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        assert "<script>" not in html, path
        assert " onclick=" not in html and " onload=" not in html, path


def _production(tmp_path):
    return create_app("production", {
        "SECRET_KEY": secrets.token_hex(32), "FIELD_ENCRYPTION_KEYS": [Fernet.generate_key().decode()],
        "AUDIT_HMAC_KEY": secrets.token_hex(32), "DATA_DIR": str(tmp_path / "p"), "LOG_DIR": str(tmp_path / "pl"),
    })


def test_production_forces_https_and_hsts(tmp_path):
    """TC-S-31 / T-16: plain HTTP is redirected; HTTPS responses carry HSTS."""
    client = _production(tmp_path).test_client()
    redirect = client.get("/", base_url="http://localhost")
    assert redirect.status_code in (301, 302) and redirect.headers["Location"].startswith("https://")
    secure = client.get("/auth/login", base_url="https://localhost")
    assert "max-age=31536000" in secure.headers["Strict-Transport-Security"]
    cookie = secure.headers.get("Set-Cookie", "")
    assert cookie.startswith("__Host-sscms_session=") and "Secure" in cookie and "Path=/" in cookie


def test_unknown_host_header_is_refused(tmp_path):
    """TC-S-31: with TRUSTED_HOSTS set, requests for another host name are rejected."""
    app = create_app("testing", {
        "SECRET_KEY": secrets.token_hex(32), "FIELD_ENCRYPTION_KEYS": [Fernet.generate_key().decode()],
        "AUDIT_HMAC_KEY": secrets.token_hex(32), "DATA_DIR": str(tmp_path / "h"), "LOG_DIR": str(tmp_path / "hl"),
        "TRUSTED_HOSTS": ["support.example.ac.uk"]})
    client = app.test_client()
    assert client.get("/", headers={"Host": "evil.example.com"}).status_code == 400
    assert client.get("/", base_url="http://support.example.ac.uk").status_code == 200


def test_production_has_debug_off(tmp_path):
    """TC-S-22 / T-14"""
    production = _production(tmp_path)
    assert production.debug is False and production.config["DEMO_TOOLS_ENABLED"] is False


def test_production_refuses_to_start_without_secrets(tmp_path):
    """TC-S-30 / T-14: no default or empty keys are ever used."""
    import pytest

    with pytest.raises(RuntimeError, match="Insecure configuration"):
        create_app("production", {"SECRET_KEY": "", "FIELD_ENCRYPTION_KEYS": [], "AUDIT_HMAC_KEY": "",
                                  "DATA_DIR": str(tmp_path / "x"), "LOG_DIR": str(tmp_path / "y")})


def test_env_file_is_ignored_by_git():
    """TC-S-30: the real .env (secrets) can never be committed."""
    root = os.path.join(os.path.dirname(__file__), "..", "..")
    with open(os.path.join(root, ".gitignore"), encoding="utf-8") as handle:
        ignored = handle.read().splitlines()
    assert ".env" in ignored and "*.db" in ignored
    with open(os.path.join(root, ".env.example"), encoding="utf-8") as handle:
        example = handle.read()
    assert "SECRET_KEY=\n" in example and "FIELD_ENCRYPTION_KEYS=\n" in example
