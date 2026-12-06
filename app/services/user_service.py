# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Account rules: student registration and administration of users.

Threat T-22 (registering as staff or admin): the role of a self-registered
account is fixed to "student" in this module. It is never read from the
request, so adding role=admin to the form data has no effect.
"""

import secrets
import sqlite3

from ..audit import AuditAction, record_event
from ..db import transaction
from ..repositories import users_repo
from ..security.passwords import hash_password
from ..utils import now_iso
from .auth_service import normalise_email


class DuplicateAccountError(Exception):
    """The email or student ID is already registered."""


def register_student(full_name: str, email: str, student_number: str, course: str, password: str) -> int:
    email = normalise_email(email)
    if users_repo.email_exists(email) or users_repo.student_number_exists(student_number):
        record_event(AuditAction.REGISTER, outcome="failure", actor_label=email, details="duplicate email or student ID")
        raise DuplicateAccountError()

    password_hash = hash_password(password)
    now = now_iso()
    try:
        # Both rows are saved together, or neither is saved.
        with transaction("users"):
            user_id = users_repo.insert_user(email, full_name.strip(), password_hash, "student", False, now)
            users_repo.insert_student_profile(user_id, student_number, course.strip())
    except sqlite3.IntegrityError:
        # Two people registering the same details at the same moment: the
        # UNIQUE constraints in the database are the final guard.
        raise DuplicateAccountError() from None

    record_event(AuditAction.REGISTER, user=users_repo.get_by_id(user_id), target_type="user", target_id=user_id)
    return user_id


# ---------------------------------------------------------------- administration
# Rules that protect the system from mistakes or misuse by an administrator
# (threat T-25): an admin cannot change their own role or deactivate
# themselves, and the last active admin can never be removed. Every change is
# audited, and every change of privilege ends the target user's sessions.

STAFF_ROLES = ("staff", "admin")


class UserAdminError(Exception):
    """An admin action that is not allowed; the message is shown to the admin."""


def generate_temporary_password() -> str:
    """16 random URL-safe characters (about 96 bits). Shown to the admin once."""
    return secrets.token_urlsafe(12)


def _target(user_id: int):
    user = users_repo.get_by_id(user_id)
    if user is None:
        raise UserAdminError("That user does not exist.")
    return user


def create_staff_account(admin, full_name: str, email: str, role: str) -> tuple[int, str]:
    if role not in STAFF_ROLES:
        raise UserAdminError("Only staff and admin accounts can be created here.")
    email = normalise_email(email)
    if users_repo.email_exists(email):
        raise UserAdminError("An account with this email address already exists.")
    temporary = generate_temporary_password()
    try:
        with transaction("users"):
            user_id = users_repo.insert_user(email, full_name.strip(), hash_password(temporary), role, True, now_iso())
    except sqlite3.IntegrityError:
        raise UserAdminError("An account with this email address already exists.") from None
    record_event(AuditAction.USER_CREATED, user=admin, target_type="user", target_id=user_id, details=f"role {role}")
    return user_id, temporary


def change_role(admin, user_id: int, new_role: str) -> None:
    target = _target(user_id)
    if target.id == admin.id:
        raise UserAdminError("You cannot change your own role. Ask another administrator.")
    if new_role not in STAFF_ROLES or target.role not in STAFF_ROLES:
        # Student accounts are linked to a student record, so they are never
        # turned into staff accounts (and staff are never turned into students).
        raise UserAdminError("Roles can only be changed between staff and admin.")
    if new_role == target.role:
        raise UserAdminError(f"{target.full_name} already has the {new_role} role.")
    if target.role == "admin" and target.is_active and users_repo.count_active_admins() <= 1:
        raise UserAdminError("This is the last active administrator, so the role cannot be changed.")
    with transaction("users"):
        users_repo.set_role(target.id, new_role, now_iso())  # also ends their sessions
    record_event(AuditAction.ROLE_CHANGED, user=admin, target_type="user", target_id=target.id,
                 details=f"{target.role} -> {new_role}")


def set_active(admin, user_id: int, active: bool) -> None:
    target = _target(user_id)
    if target.id == admin.id:
        raise UserAdminError("You cannot deactivate your own account.")
    if bool(target.is_active) == active:
        raise UserAdminError(f"This account is already {'active' if active else 'deactivated'}.")
    if not active and target.role == "admin" and users_repo.count_active_admins() <= 1:
        raise UserAdminError("This is the last active administrator and cannot be deactivated.")
    with transaction("users"):
        users_repo.set_active(target.id, active, now_iso())  # also ends their sessions
    record_event(AuditAction.USER_ACTIVATED if active else AuditAction.USER_DEACTIVATED,
                 user=admin, target_type="user", target_id=target.id)


def unlock(admin, user_id: int) -> None:
    target = _target(user_id)
    with transaction("users"):
        users_repo.unlock(target.id, now_iso())
    record_event(AuditAction.USER_UNLOCKED, user=admin, target_type="user", target_id=target.id)


def reset_password(admin, user_id: int) -> str:
    target = _target(user_id)
    if target.id == admin.id:
        raise UserAdminError("Use 'Change password' on your own account page instead.")
    temporary = generate_temporary_password()
    now = now_iso()
    with transaction("users"):
        users_repo.update_password(target.id, hash_password(temporary), True, now)
        users_repo.unlock(target.id, now)
    record_event(AuditAction.PASSWORD_RESET, user=admin, target_type="user", target_id=target.id)
    return temporary


def reset_mfa(admin, user_id: int) -> None:
    target = _target(user_id)
    if target.id == admin.id:
        raise UserAdminError("Another administrator must reset your two-step login.")
    with transaction("users"):
        users_repo.clear_mfa(target.id, now_iso())
    record_event(AuditAction.MFA_RESET, user=admin, target_type="user", target_id=target.id)


def list_users(role: str | None, active: int | None, page: int, page_size: int):
    return users_repo.list_users(role, active, page_size, (page - 1) * page_size)
