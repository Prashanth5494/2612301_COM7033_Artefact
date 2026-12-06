# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Unit tests for the status workflow and the access policy functions."""

import pytest

from app.models import User
from app.security import access
from app.services import case_workflow


# ---------------------------------------------------------------- TC-U-07 workflow

@pytest.mark.parametrize("current,new", [
    ("New", "In Progress"), ("New", "Closed"),
    ("In Progress", "Awaiting Student"), ("In Progress", "Closed"),
    ("Awaiting Student", "In Progress"), ("Awaiting Student", "Closed"),
    ("Closed", "In Progress"),
])
def test_allowed_transitions(current, new):
    """TC-U-07"""
    assert case_workflow.can_transition(current, new)
    case_workflow.check_transition(current, new)  # does not raise


@pytest.mark.parametrize("current,new", [
    ("New", "Awaiting Student"), ("New", "New"), ("In Progress", "New"),
    ("Awaiting Student", "New"), ("Closed", "Awaiting Student"), ("Closed", "New"),
    ("New", "Archived"), ("Unknown", "In Progress"),
])
def test_refused_transitions(current, new):
    """TC-U-07: anything not in the table is refused."""
    assert not case_workflow.can_transition(current, new)
    with pytest.raises(case_workflow.InvalidTransition):
        case_workflow.check_transition(current, new)


def test_every_status_has_a_way_forward_and_categories_match_scenario():
    """TC-U-07: no dead ends, and the six scenario categories exist."""
    for status in case_workflow.STATUSES:
        assert case_workflow.allowed_next(status)
    assert case_workflow.CATEGORIES == ("Academic", "Financial", "Wellbeing", "Disability", "Accommodation", "Other")


# ---------------------------------------------------------------- TC-U-08 access policy

def _user(uid, role):
    return User(id=uid, email=f"{role}{uid}@example.ac.uk", full_name="Test", password_hash="x", role=role)


def _case(student=1, staff=2, status="In Progress", archived=0):
    return {"student_user_id": student, "assigned_staff_id": staff, "status": status, "is_archived": archived}


STUDENT, OTHER_STUDENT = _user(1, "student"), _user(9, "student")
STAFF, OTHER_STAFF, ADMIN = _user(2, "staff"), _user(3, "staff"), _user(4, "admin")


def test_view_rules_for_each_role():
    """TC-U-08: owner student, assigned staff and admins only."""
    case = _case()
    assert access.can_view_case(STUDENT, case)
    assert not access.can_view_case(OTHER_STUDENT, case)
    assert access.can_view_case(STAFF, case)
    assert not access.can_view_case(OTHER_STAFF, case)
    assert access.can_view_case(ADMIN, case)
    assert not access.can_view_case(None, case)


def test_staff_notes_never_for_students():
    """TC-U-08 / T-11"""
    case = _case()
    assert not access.can_view_staff_notes(STUDENT, case)
    assert access.can_view_staff_notes(STAFF, case)
    assert access.can_view_staff_notes(ADMIN, case)
    assert not access.can_view_staff_notes(OTHER_STAFF, case)


def test_only_assigned_staff_change_status_or_add_notes():
    """TC-U-08: admins oversee but do not do casework (separation of duties)."""
    case = _case()
    for check in (access.can_change_status, access.can_add_note):
        assert check(STAFF, case)
        assert not check(OTHER_STAFF, case)
        assert not check(ADMIN, case)
        assert not check(STUDENT, case)


def test_reply_rules():
    """TC-U-08: students cannot reply to closed cases; nobody writes to archived cases."""
    assert access.can_reply(STUDENT, _case())
    assert not access.can_reply(STUDENT, _case(status="Closed"))
    assert access.can_reply(STAFF, _case(status="Closed"))
    assert not access.can_reply(STAFF, _case(status="Closed", archived=1))
    assert not access.can_reply(ADMIN, _case())


def test_assign_and_archive_are_admin_only():
    """TC-U-08"""
    assert access.can_assign(ADMIN, _case())
    assert not access.can_assign(STAFF, _case())
    assert not access.can_assign(ADMIN, _case(status="Closed", archived=1))
    assert access.can_archive(ADMIN, _case(status="Closed"))
    assert not access.can_archive(ADMIN, _case(status="In Progress"))
    assert not access.can_archive(STAFF, _case(status="Closed"))
