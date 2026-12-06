# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""STRIDE - Denial of service (T-18 to T-20) and Elevation of privilege (T-22 to T-26)."""

import pytest

from app.db import transaction
from app.repositories import audit_repo, users_repo
from app.utils import now_iso
from tests.conftest import PASSWORD, create_user, get_csrf, login, make_app, post_form

# ---------------------------------------------------------------- Denial of service


def test_login_is_rate_limited(tmp_path):
    """TC-S-24 / T-18: too many login attempts from one address get 429."""
    app = make_app(tmp_path, RATELIMIT_ENABLED=True, LOGIN_RATE_LIMIT="3 per minute")
    client = app.test_client()
    codes = [post_form(client, "/auth/login", {"email": f"u{i}@student.example.ac.uk", "password": "x" * 12}).status_code
             for i in range(4)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429
    assert "Too many requests" in post_form(client, "/auth/login", {"email": "a@b.ac.uk", "password": "y"}).get_data(as_text=True)
    with app.app_context():
        assert "RATE_LIMITED" in [r["action"] for r in audit_repo.recent(5)]


def test_very_large_request_is_refused(client):
    """TC-S-25 / T-19: bodies over 64 KB are rejected before processing."""
    response = client.post("/auth/login", data={"email": "a" * (70 * 1024), "password": "x"})
    assert response.status_code == 413


def test_too_many_form_fields_are_refused(client):
    """TC-S-25 / T-19: a multipart request with hundreds of parts is rejected
    early (URL-encoded bodies are already capped by the 64 KB size limit)."""
    fields = {f"f{i}": "x" for i in range(200)}
    response = client.post("/auth/login", data=fields, content_type="multipart/form-data")
    assert response.status_code == 413


def test_lockout_ends_by_itself_and_admin_can_unlock(client, app, world):
    """TC-S-33 / T-20: a deliberate lockout only blocks the victim for a short time."""
    with app.app_context():
        with transaction("users"):
            users_repo.record_failed_login(world.student_a.id, 1, "2000-01-01T00:00:00+00:00", now_iso())
        assert not users_repo.get_by_id(world.student_a.id).is_locked()  # lock time already passed
    assert login(client, app, world.student_a).status_code == 200

    other = app.test_client()
    for _ in range(5):
        post_form(other, "/auth/login", {"email": world.student_b.email, "password": "Wrong-Password-12"})
    admin = app.test_client()
    login(admin, app, world.admin)
    base = f"/admin/users/{world.student_b.id}"
    post_form(admin, base, {}, action=base + "/unlock")
    assert login(other, app, world.student_b).status_code == 200
    assert "My support requests" in other.get("/student/").get_data(as_text=True)


# ---------------------------------------------------------------- Elevation of privilege

def test_registration_cannot_choose_a_role(client, app):
    """TC-S-12 / T-22: an extra role=admin field is ignored."""
    post_form(client, "/auth/register", {
        "full_name": "Sneaky Person", "student_number": "2400555", "course": "BSc Computing",
        "email": "sneaky@student.example.ac.uk", "password": PASSWORD, "confirm_password": PASSWORD,
        "privacy_ack": "y", "role": "admin"})
    with app.app_context():
        assert users_repo.get_by_email("sneaky@student.example.ac.uk").role == "student"


@pytest.mark.parametrize("path", ["/staff/", "/admin/", "/admin/cases", "/admin/users", "/admin/audit",
                                  "/admin/users/new"])
def test_student_cannot_reach_staff_or_admin_pages(client, app, world, path):
    """TC-S-26 / T-23"""
    login(client, app, world.student_a)
    assert client.get(path).status_code == 403


@pytest.mark.parametrize("path", ["/admin/", "/admin/users", "/admin/audit", "/student/"])
def test_staff_cannot_reach_admin_or_student_pages(client, app, world, path):
    """TC-S-26 / T-23"""
    login(client, app, world.staff_1)
    assert client.get(path).status_code == 403


def test_staff_cannot_do_admin_case_actions(client, app, world):
    """TC-S-27 / T-24: assign and archive are admin-only, even with a valid token."""
    login(client, app, world.staff_1)
    token = get_csrf(client, "/staff/")
    assert client.post(f"/admin/cases/{world.case_a}/assign",
                       data={"csrf_token": token, "staff_id": world.staff_1.id}).status_code == 403
    assert client.post(f"/admin/cases/{world.case_a}/archive", data={"csrf_token": token, "confirm": "y"}).status_code == 403
    assert client.get(f"/staff/cases/{world.case_b}").status_code == 403  # unassigned case


def test_admin_cannot_change_own_role_or_deactivate_self(client, app, world):
    """TC-S-28 / T-25"""
    login(client, app, world.admin)
    base = f"/admin/users/{world.admin.id}"
    role = post_form(client, base, {"role": "staff"}, action=base + "/role", follow_redirects=True)
    assert "cannot change your own role" in role.get_data(as_text=True)
    off = post_form(client, base, {}, action=base + "/deactivate", follow_redirects=True)
    assert "cannot deactivate your own account" in off.get_data(as_text=True)
    with app.app_context():
        me = users_repo.get_by_id(world.admin.id)
        assert me.role == "admin" and me.is_active


def test_last_active_admin_is_protected(app, world):
    """TC-S-28 / T-25: even another admin cannot remove the only remaining admin."""
    second = create_user(app, "second@staff.example.ac.uk", "admin", "Second Admin")
    client = app.test_client()
    login(client, app, second)
    base = f"/admin/users/{world.admin.id}"
    post_form(client, base, {}, action=base + "/deactivate")  # allowed: two admins exist
    from app.services import user_service

    with app.app_context():
        with pytest.raises(user_service.UserAdminError, match="last active administrator"):
            user_service.change_role(users_repo.get_by_id(world.admin.id), second.id, "staff")


def test_deactivated_or_demoted_users_lose_access_at_once(app, world):
    """TC-S-29 / T-26: the old session stops working on the very next request."""
    staff = app.test_client()
    login(staff, app, world.staff_1)
    assert staff.get("/staff/").status_code == 200
    admin = app.test_client()
    login(admin, app, world.admin)
    base = f"/admin/users/{world.staff_1.id}"
    post_form(admin, base, {}, action=base + "/deactivate")
    assert staff.get("/staff/").status_code == 302

    promoted = app.test_client()
    login(promoted, app, world.staff_2)
    base = f"/admin/users/{world.staff_2.id}"
    post_form(admin, base, {"role": "admin"}, action=base + "/role")
    response = promoted.get("/staff/")
    assert response.status_code == 302 and "/auth/login" in response.headers["Location"]
