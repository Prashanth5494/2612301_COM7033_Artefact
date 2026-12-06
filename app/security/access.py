# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Authorisation: role checks on routes and object-level checks on cases.

Two layers, both needed:
  1. roles_required() on every route: a student can never reach a staff or
     admin page, whatever URL they type (threat T-23, deny by default).
  2. can_* functions on every case: even inside the right area, a user may
     only touch the cases they are allowed to (threats T-10 and T-24, IDOR).
The checks run on every request ("complete mediation"), not only at login.
"""

from functools import wraps

from flask import abort, request
from flask_login import current_user


def roles_required(*roles: str):
    """Allow the route only for logged-in users whose role is in `roles`."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                # login_required normally runs first; this is a second guard.
                abort(401)
            if current_user.role not in roles:
                from ..audit import AuditAction, record_event

                record_event(AuditAction.ACCESS_DENIED, outcome="denied",
                             target_type="route", target_id=request.path,
                             details=f"role {current_user.role} tried a {'/'.join(roles)} page")
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


# ---------------------------------------------------------------- case policies
# `case` is a row from support_cases. The functions return True or False and
# never raise, so they are easy to test one by one.

def can_view_case(user, case) -> bool:
    if user is None or case is None or not user.is_authenticated:
        return False
    if user.role == "admin":
        return True
    if user.role == "staff":
        return case["assigned_staff_id"] == user.id
    if user.role == "student":
        return case["student_user_id"] == user.id
    return False


def can_view_staff_notes(user, case) -> bool:
    """Internal notes: assigned staff and admins only. Never students."""
    return user.role in ("staff", "admin") and can_view_case(user, case)


def can_add_note(user, case) -> bool:
    return user.role == "staff" and can_view_case(user, case) and not case["is_archived"]


def can_change_status(user, case) -> bool:
    return user.role == "staff" and can_view_case(user, case) and not case["is_archived"]


def can_reply(user, case) -> bool:
    """Student-visible messages: the owner (while open) and the assigned staff."""
    if case["is_archived"] or not can_view_case(user, case):
        return False
    if user.role == "student":
        return case["status"] != "Closed"
    return user.role == "staff"


def can_assign(user, case) -> bool:
    return user.role == "admin" and not case["is_archived"]


def can_archive(user, case) -> bool:
    return user.role == "admin" and case["status"] == "Closed" and not case["is_archived"]
