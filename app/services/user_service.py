"""Account rules: student registration and administration of users.

Threat T-22 (registering as staff or admin): the role of a self-registered
account is fixed to "student" in this module. It is never read from the
request, so adding role=admin to the form data has no effect.
"""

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
