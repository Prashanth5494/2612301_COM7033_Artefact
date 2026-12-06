# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Integration tests: the student, staff and admin case workflows end to end
through the routes, using the real databases."""

import re

from app.repositories import audit_repo, cases_repo, users_repo
from tests.conftest import NOTE_TEXT, login, post_form

NEW_CASE = {"category": "Accommodation", "title": "Broken heating in flat",
            "description": "The heating in my student flat has not worked for a week.", "privacy_ack": "y"}


def _case(app, case_id):
    with app.app_context():
        return dict(cases_repo.get_case(case_id))


def test_student_submits_request_and_sees_it(client, app, world):
    """TC-I-07: created with status New, a reference, encrypted text and an audit entry."""
    login(client, app, world.student_a)
    page = post_form(client, "/student/cases/new", NEW_CASE, follow_redirects=True).get_data(as_text=True)
    assert "Broken heating in flat" in page and "has been sent" in page
    ref = re.search(r"SR-\d{4}-\d{5}", page).group(0)
    with app.app_context():
        rows = cases_repo.list_for_student(world.student_a.id)
        new = next(r for r in rows if r["reference"] == ref)
        assert new["status"] == "New" and new["category"] == "Accommodation"
        assert "heating" not in new["description_enc"]
        actions = [r["action"] for r in audit_repo.recent(20)]
        assert "CASE_CREATED" in actions
    dashboard = client.get("/student/").get_data(as_text=True)
    assert ref in dashboard and "Exam stress" in dashboard and "Rent help" not in dashboard


def test_student_reply_moves_awaiting_student_to_in_progress(client, app, world):
    """TC-I-08"""
    staff = app.test_client()
    login(staff, app, world.staff_1)
    post_form(staff, f"/staff/cases/{world.case_a}", {"status": "Awaiting Student"},
              action=f"/staff/cases/{world.case_a}/status")
    assert _case(app, world.case_a)["status"] == "Awaiting Student"
    login(client, app, world.student_a)
    page = client.get("/student/").get_data(as_text=True)
    assert "Waiting for your reply" in page
    post_form(client, f"/student/cases/{world.case_a}", {"body": "Here is the information you asked for."},
              action=f"/student/cases/{world.case_a}/reply")
    assert _case(app, world.case_a)["status"] == "In Progress"


def test_student_cannot_reply_to_closed_case(client, app, world):
    """TC-I-09"""
    staff = app.test_client()
    login(staff, app, world.staff_1)
    post_form(staff, f"/staff/cases/{world.case_a}", {"status": "Closed"}, action=f"/staff/cases/{world.case_a}/status")
    login(client, app, world.student_a)
    page = client.get(f"/student/cases/{world.case_a}").get_data(as_text=True)
    assert "This request is closed" in page
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    response = client.post(f"/student/cases/{world.case_a}/reply", data={"csrf_token": token, "body": "One more thing"})
    assert response.status_code == 403


def test_staff_handles_assigned_case(client, app, world):
    """TC-I-10: caseload, status change, message, internal note and history."""
    login(client, app, world.staff_1)
    caseload = client.get("/staff/").get_data(as_text=True)
    assert "Exam stress" in caseload and "Rent help" not in caseload
    page = client.get(f"/staff/cases/{world.case_a}").get_data(as_text=True)
    assert NOTE_TEXT in page and "Internal staff notes" in page and "Assigned to Priya Nair" in page
    base = f"/staff/cases/{world.case_a}"
    assert post_form(client, base, {"status": "Awaiting Student"}, action=base + "/status").status_code == 302
    assert post_form(client, base, {"body": "Could you send your timetable?"}, action=base + "/message").status_code == 302
    assert post_form(client, base, {"body": "Second internal note"}, action=base + "/note").status_code == 302
    page = client.get(base).get_data(as_text=True)
    assert "Could you send your timetable?" in page and "Second internal note" in page
    assert "Status changed from In Progress to Awaiting Student" in page
    filtered = client.get("/staff/?status=New").get_data(as_text=True)
    assert "Exam stress" not in filtered


def test_admin_assigns_case_and_staff_receives_it(client, app, world):
    """TC-I-11"""
    login(client, app, world.admin)
    response = post_form(client, f"/admin/cases/{world.case_b}", {"staff_id": str(world.staff_2.id)},
                         action=f"/admin/cases/{world.case_b}/assign")
    assert response.status_code == 302
    assert _case(app, world.case_b)["assigned_staff_id"] == world.staff_2.id
    staff = app.test_client()
    login(staff, app, world.staff_2)
    assert "Rent help" in staff.get("/staff/").get_data(as_text=True)


def test_admin_cannot_assign_to_a_student_or_twice(client, app, world):
    """TC-I-11: only active staff accounts are valid assignees."""
    login(client, app, world.admin)
    page = post_form(client, f"/admin/cases/{world.case_b}", {"staff_id": str(world.student_a.id)},
                     action=f"/admin/cases/{world.case_b}/assign")
    assert page.status_code == 400
    again = post_form(client, f"/admin/cases/{world.case_a}", {"staff_id": str(world.staff_1.id)},
                      action=f"/admin/cases/{world.case_a}/assign", follow_redirects=True)
    assert "already assigned" in again.get_data(as_text=True)


def test_archive_only_after_closing(client, app, world):
    """TC-I-12: open cases cannot be archived; archived cases become read-only."""
    login(client, app, world.admin)
    page = client.get(f"/admin/cases/{world.case_a}").get_data(as_text=True)
    assert "can be archived once the assigned staff member has closed it" in page
    refused = post_form(client, f"/admin/cases/{world.case_a}", {"confirm": "y"}, action=f"/admin/cases/{world.case_a}/archive",
                        follow_redirects=True)
    assert "Only closed cases can be archived" in refused.get_data(as_text=True)

    staff = app.test_client()
    login(staff, app, world.staff_1)
    post_form(staff, f"/staff/cases/{world.case_a}", {"status": "Closed"}, action=f"/staff/cases/{world.case_a}/status")
    done = post_form(client, f"/admin/cases/{world.case_a}", {"confirm": "y"}, action=f"/admin/cases/{world.case_a}/archive")
    assert done.status_code == 302 and _case(app, world.case_a)["is_archived"] == 1
    assert "Exam stress" in client.get("/admin/cases?archived=1").get_data(as_text=True)
    assert "Exam stress" not in staff.get("/staff/").get_data(as_text=True)
    read_only = staff.get(f"/staff/cases/{world.case_a}").get_data(as_text=True)
    assert "archived and read-only" in read_only
    blocked = post_form(staff, f"/staff/cases/{world.case_a}", {"body": "late note"}, action=f"/staff/cases/{world.case_a}/note")
    assert blocked.status_code == 403


def test_admin_filters_and_overview(client, app, world):
    """TC-I-15: dashboard figures and fixed-query filters."""
    login(client, app, world.admin)
    overview = client.get("/admin/").get_data(as_text=True)
    assert "Service overview" in overview and "Waiting to be assigned" in overview
    assert "Rent help" in client.get("/admin/cases?assigned=none").get_data(as_text=True)
    assert "Rent help" not in client.get(f"/admin/cases?assigned={world.staff_1.id}").get_data(as_text=True)
    assert "Exam stress" in client.get("/admin/cases?student_number=2400101").get_data(as_text=True)
    assert "No cases found" in client.get("/admin/cases?student_number=9999999").get_data(as_text=True)
    assert "Format SR-2026-00012" in client.get("/admin/cases?reference=bad").get_data(as_text=True)


def test_admin_user_management(client, app, world):
    """TC-I-13: create, change role, deactivate, reactivate, unlock, reset password and MFA."""
    login(client, app, world.admin)
    created = post_form(client, "/admin/users/new", {"full_name": "Sara Ahmed", "email": "sara@staff.example.ac.uk",
                                                     "role": "staff"}).get_data(as_text=True)
    assert "Account created" in created and "secret-box" in created
    with app.app_context():
        sara = users_repo.get_by_email("sara@staff.example.ac.uk")
        assert sara.role == "staff" and sara.must_change_password == 1
    base = f"/admin/users/{sara.id}"
    assert post_form(client, base, {"role": "admin"}, action=base + "/role").status_code == 302
    assert post_form(client, base, {}, action=base + "/deactivate").status_code == 302
    with app.app_context():
        assert users_repo.get_by_id(sara.id).role == "admin"
        assert users_repo.get_by_id(sara.id).is_active is False
    assert post_form(client, base, {}, action=base + "/activate").status_code == 302
    assert post_form(client, base, {}, action=base + "/unlock").status_code == 302
    reset = post_form(client, base, {}, action=base + "/reset-password").get_data(as_text=True)
    assert "Password reset" in reset
    staff_base = f"/admin/users/{world.staff_1.id}"
    assert post_form(client, staff_base, {}, action=staff_base + "/reset-mfa").status_code == 302
    with app.app_context():
        assert users_repo.get_by_id(world.staff_1.id).mfa_enabled == 0
        actions = {r["action"] for r in audit_repo.recent(30)}
    assert {"USER_CREATED", "ROLE_CHANGED", "USER_DEACTIVATED", "USER_ACTIVATED", "USER_UNLOCKED",
            "PASSWORD_RESET", "MFA_RESET"} <= actions
    listing = client.get("/admin/users?role=staff").get_data(as_text=True)
    assert "Priya Nair" in listing and "Asha Verma" not in listing


def test_student_role_cannot_be_changed(client, app, world):
    """TC-I-13: student accounts keep the student role."""
    login(client, app, world.admin)
    base = f"/admin/users/{world.student_a.id}"
    page = post_form(client, base, {"role": "staff"}, action=base + "/role", follow_redirects=True)
    assert "Roles can only be changed between staff and admin" in page.get_data(as_text=True)


def test_audit_log_view_filters_and_verify(client, app, world):
    """TC-I-15: the audit log is viewable, filterable and verifiable."""
    login(client, app, world.admin)
    page = client.get("/admin/audit?action=CASE_ASSIGNED").get_data(as_text=True)
    assert "CASE_ASSIGNED" in page and "LOGIN_SUCCESS</td>" not in page
    assert client.get("/admin/audit?date_from=2020-01-01&date_to=2099-12-31").status_code == 200
    verified = post_form(client, "/admin/audit", {}, action="/admin/audit/verify", follow_redirects=True)
    assert "Audit log intact" in verified.get_data(as_text=True)
