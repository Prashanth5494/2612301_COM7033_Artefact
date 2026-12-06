# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Shared pytest fixtures and helpers.

Every test gets its own Flask app with:
  * three brand-new SQLite databases in a temporary folder
  * freshly generated keys (never the developer's real .env keys)
so tests never touch real data and cannot affect each other. CSRF protection
stays ON in every test: the helpers read the token from the page exactly as a
browser would, which also proves that every form carries a token.
"""

import re
import secrets
import time
from dataclasses import dataclass

import pytest
from cryptography.fernet import Fernet

from app import create_app
from app import db as app_db
from app.db import transaction
from app.repositories import users_repo
from app.security import mfa
from app.security.crypto import encrypt_text
from app.security.passwords import hash_password
from app.services import case_service
from app.utils import now_iso

PASSWORD = "Blue-Kettle-Rain-42"
_CSRF = re.compile(r'name="csrf_token" value="([^"]+)"')


def make_app(tmp_path, **overrides):
    config = {
        "SECRET_KEY": secrets.token_hex(32),
        "FIELD_ENCRYPTION_KEYS": [Fernet.generate_key().decode()],
        "AUDIT_HMAC_KEY": secrets.token_hex(32),
        "DATA_DIR": str(tmp_path / "data"),
        "LOG_DIR": str(tmp_path / "logs"),
    }
    config.update(overrides)
    application = create_app("testing", config)
    app_db.init_schema(application)
    return application


@pytest.fixture
def app(tmp_path):
    return make_app(tmp_path)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def app_ctx(app):
    """An application context for unit tests that call services directly."""
    with app.app_context():
        yield app


# ---------------------------------------------------------------- helpers

def csrf_from(html: str) -> str:
    match = _CSRF.search(html)
    assert match, "page has no CSRF token"
    return match.group(1)


def get_csrf(client, path: str) -> str:
    return csrf_from(client.get(path).get_data(as_text=True))


def post_form(client, page: str, data: dict, action: str | None = None, **kwargs):
    """GET the page to obtain a CSRF token, then POST the form to `action` (or the page)."""
    token = get_csrf(client, page)
    return client.post(action or page, data={"csrf_token": token, **data}, **kwargs)


@dataclass
class Person:
    id: int
    email: str
    role: str
    secret: str | None = None


def create_user(app, email: str, role: str = "student", name: str = "Test Person",
                student_number: str | None = None, with_mfa: bool | None = None,
                must_change: bool = False, password: str = PASSWORD) -> Person:
    """Insert a user straight into users.db (faster than the registration form)."""
    with app.app_context():
        now = now_iso()
        with transaction("users"):
            uid = users_repo.insert_user(email, name, hash_password(password), role, must_change, now)
            if role == "student":
                users_repo.insert_student_profile(uid, student_number or f"{2400000 + uid:07d}", "MSc Testing")
            secret = None
            if with_mfa if with_mfa is not None else role in ("staff", "admin"):
                secret = mfa.new_secret()
                users_repo.store_mfa_secret(uid, encrypt_text(secret), now)
                users_repo.enable_mfa(uid, 0, now)
    return Person(uid, email, role, secret)


def next_code(app, person: Person) -> str:
    """A valid TOTP code that has not been used yet (respects replay protection)."""
    with app.app_context():
        last = users_repo.get_by_id(person.id).mfa_last_timestep or 0
    step = max(int(time.time()) // 30, last + 1)
    return mfa.current_code(person.secret, step * 30)


def login(client, app, person: Person, password: str = PASSWORD, follow: bool = True):
    """Log in through the real login (and MFA) pages."""
    response = post_form(client, "/auth/login", {"email": person.email, "password": password})
    if person.secret and response.status_code == 302 and response.headers["Location"].endswith("/auth/mfa"):
        response = post_form(client, "/auth/mfa", {"code": next_code(app, person)})
    if follow and response.status_code == 302:
        return client.get(response.headers["Location"], follow_redirects=True)
    return response


@dataclass
class World:
    student_a: Person
    student_b: Person
    staff_1: Person
    staff_2: Person
    admin: Person
    case_a: int  # student A, assigned to staff 1, In Progress, has a note
    case_b: int  # student B, New, unassigned


NOTE_TEXT = "INTERNAL-NOTE-secret-wording-for-tests"


@pytest.fixture
def world(app) -> World:
    """A small, realistic data set used by many integration and security tests."""
    a = create_user(app, "asha@student.example.ac.uk", "student", "Asha Verma", "2400101")
    b = create_user(app, "rahul@student.example.ac.uk", "student", "Rahul Mehta", "2400102")
    s1 = create_user(app, "priya@staff.example.ac.uk", "staff", "Priya Nair")
    s2 = create_user(app, "daniel@staff.example.ac.uk", "staff", "Daniel Hughes")
    ad = create_user(app, "meera@staff.example.ac.uk", "admin", "Meera Iyer")
    with app.app_context():
        get = users_repo.get_by_id
        from app.repositories import cases_repo

        case_a, _ = case_service.submit_case(get(a.id), "Wellbeing", "Exam stress",
                                             "I am finding it hard to sleep before exams.")
        case_service.assign(get(ad.id), cases_repo.get_case(case_a), s1.id)
        case_service.change_status(get(s1.id), cases_repo.get_case(case_a), "In Progress")
        case_service.add_note(get(s1.id), cases_repo.get_case(case_a), NOTE_TEXT)
        case_b, _ = case_service.submit_case(get(b.id), "Financial", "Rent help",
                                             "My hours were cut and rent is due next week.")
    return World(a, b, s1, s2, ad, case_a, case_b)
