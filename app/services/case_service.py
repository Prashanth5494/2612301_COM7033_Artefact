# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Business rules for support cases, used by the student, staff and admin areas.

Every function that touches one case first loads it through load_case_for(),
which checks object-level permission. A denied attempt returns 403 and is
written to the audit log. Text is encrypted before it is stored and decrypted
only here, just before it is shown to someone who is allowed to see it.
"""

from dataclasses import dataclass, field
from datetime import timedelta

from flask import abort

from ..audit import AuditAction, record_event
from ..db import transaction
from ..repositories import audit_repo, cases_repo, users_repo
from ..security import access
from ..security.crypto import decrypt_text, encrypt_text, get_cipher
from ..utils import now_iso, to_iso, utc_now
from . import case_workflow


class CaseActionError(Exception):
    """A request that is allowed in principle but not possible right now
    (for example assigning a case to someone who is not active staff)."""


@dataclass
class CaseSummary:
    """Row shown in a list. Only the title is decrypted, not the description."""

    id: int
    reference: str
    category: str
    title: str
    status: str
    is_archived: bool
    submitted_at: str
    updated_at: str
    student_name: str = ""
    student_number: str = ""
    staff_name: str = ""


@dataclass
class CaseDetail:
    id: int
    reference: str
    category: str
    title: str
    description: str
    status: str
    is_archived: bool
    submitted_at: str
    updated_at: str
    closed_at: str | None
    archived_at: str | None
    student: object
    assigned_staff: object | None
    allowed_statuses: tuple = field(default_factory=tuple)


# ---------------------------------------------------------------- loading and access

def load_case_for(user, case_id: int, purpose: str = "view"):
    """Return the case row if `user` may see it. Otherwise stop with 404 or 403."""
    row = cases_repo.get_case(case_id)
    if row is None:
        abort(404)
    if not access.can_view_case(user, row):
        record_event(AuditAction.ACCESS_DENIED, user=user, outcome="denied", target_type="case", target_id=case_id,
                     details=f"{user.role} is not allowed to {purpose} this case")
        abort(403)
    return row


def _deny(user, row, purpose: str):
    record_event(AuditAction.ACCESS_DENIED, user=user, outcome="denied", target_type="case", target_id=row["id"],
                 details=f"{user.role} is not allowed to {purpose} this case")
    abort(403)


def summaries(rows) -> list[CaseSummary]:
    people = users_repo.get_many(
        [r["student_user_id"] for r in rows] + [r["assigned_staff_id"] for r in rows]
    )
    result = []
    for r in rows:
        student = people.get(r["student_user_id"])
        staff = people.get(r["assigned_staff_id"])
        result.append(CaseSummary(
            id=r["id"], reference=r["reference"], category=r["category"],
            title=decrypt_text(r["title_enc"]), status=r["status"], is_archived=bool(r["is_archived"]),
            submitted_at=r["submitted_at"], updated_at=r["updated_at"],
            student_name=student.full_name if student else "Unknown",
            student_number=(student.student_number or "") if student else "",
            staff_name=staff.full_name if staff else "",
        ))
    return result


def detail(row) -> CaseDetail:
    people = users_repo.get_many([row["student_user_id"], row["assigned_staff_id"]])
    return CaseDetail(
        id=row["id"], reference=row["reference"], category=row["category"],
        title=decrypt_text(row["title_enc"]), description=decrypt_text(row["description_enc"]),
        status=row["status"], is_archived=bool(row["is_archived"]),
        submitted_at=row["submitted_at"], updated_at=row["updated_at"],
        closed_at=row["closed_at"], archived_at=row["archived_at"],
        student=people.get(row["student_user_id"]),
        assigned_staff=people.get(row["assigned_staff_id"]),
        allowed_statuses=() if row["is_archived"] else case_workflow.allowed_next(row["status"]),
    )


def messages(row) -> list[dict]:
    """Student-visible updates. Staff notes are NOT read here, ever."""
    rows = cases_repo.list_updates(row["id"])
    people = users_repo.get_many([r["author_user_id"] for r in rows])
    return [{
        "author": people[r["author_user_id"]].full_name if r["author_user_id"] in people else "Unknown",
        "author_role": r["author_role"],
        "body": decrypt_text(r["body_enc"]),
        "created_at": r["created_at"],
    } for r in rows]


def staff_notes(user, row) -> list[dict]:
    """Internal notes, only for assigned staff and admins (checked again here)."""
    if not access.can_view_staff_notes(user, row):
        _deny(user, row, "read internal notes of")
    rows = cases_repo.list_notes(row["id"])
    people = users_repo.get_many([r["author_user_id"] for r in rows])
    return [{
        "author": people[r["author_user_id"]].full_name if r["author_user_id"] in people else "Unknown",
        "body": decrypt_text(r["body_enc"]),
        "created_at": r["created_at"],
    } for r in rows]


# Event types that are safe to show in the student's own timeline. Internal
# note events are left out, so students do not even see that a note exists.
_STUDENT_VISIBLE_EVENTS = {"CREATED", "STATUS_CHANGED", "ASSIGNED", "ARCHIVED", "REOPENED", "UPDATE_ADDED"}


def history(user, row) -> list[dict]:
    rows = cases_repo.list_history(row["id"])
    if user.role == "student":
        rows = [r for r in rows if r["event_type"] in _STUDENT_VISIBLE_EVENTS]
    ids = [r["actor_user_id"] for r in rows]
    ids += [int(r["to_value"]) for r in rows if r["event_type"] == "ASSIGNED" and r["to_value"]]
    people = users_repo.get_many(ids)
    events = []
    for r in rows:
        actor = people.get(r["actor_user_id"])
        if r["event_type"] == "CREATED":
            text = "Request submitted"
        elif r["event_type"] in ("STATUS_CHANGED", "REOPENED"):
            text = f"Status changed from {r['from_value']} to {r['to_value']}"
        elif r["event_type"] == "ASSIGNED":
            staff = people.get(int(r["to_value"])) if r["to_value"] else None
            text = f"Assigned to {staff.full_name if staff else 'a staff member'}"
        elif r["event_type"] == "UPDATE_ADDED":
            text = "Message added"
        elif r["event_type"] == "NOTE_ADDED":
            text = "Internal note added"
        else:
            text = "Case archived"
        events.append({
            "text": text,
            "actor": actor.full_name if actor else "System",
            "created_at": r["created_at"],
        })
    return events


def view_case(user, case_id: int):
    """Load a case for display and record that it was viewed (accountability)."""
    row = load_case_for(user, case_id)
    record_event(AuditAction.CASE_VIEWED, user=user, target_type="case", target_id=case_id)
    return row


# ---------------------------------------------------------------- student actions

def submit_case(student, category: str, title: str, description: str) -> tuple[int, str]:
    if student.role != "student":
        abort(403)
    if category not in case_workflow.CATEGORIES:
        raise CaseActionError("Please choose a valid category.")
    now = now_iso()
    with transaction("cases"):
        case_id, reference = cases_repo.insert_case(
            student.id, category, encrypt_text(title), encrypt_text(description), now
        )
        cases_repo.insert_history(case_id, student.id, "CREATED", None, "New", now)
    record_event(AuditAction.CASE_CREATED, user=student, target_type="case", target_id=case_id,
                 details=f"{reference} category {category}")
    return case_id, reference


def list_for_student(student) -> list[CaseSummary]:
    return summaries(cases_repo.list_for_student(student.id))


# ---------------------------------------------------------------- messages, notes, status

def add_message(user, row, body: str) -> bool:
    """Add a student-visible message. Returns True if the status moved
    automatically from Awaiting Student to In Progress."""
    if not access.can_reply(user, row):
        _deny(user, row, "reply to")
    now = now_iso()
    moved = user.role == "student" and row["status"] == "Awaiting Student"
    with transaction("cases"):
        cases_repo.insert_update(row["id"], user.id, user.role, encrypt_text(body), now)
        cases_repo.insert_history(row["id"], user.id, "UPDATE_ADDED", None, None, now)
        if moved:
            # The student has answered, so the case goes back to the adviser.
            cases_repo.set_status(row["id"], "In Progress", now)
            cases_repo.insert_history(row["id"], None, "STATUS_CHANGED", "Awaiting Student", "In Progress", now)
        else:
            cases_repo.touch(row["id"], now)
    record_event(AuditAction.CASE_UPDATE_ADDED, user=user, target_type="case", target_id=row["id"])
    if moved:
        record_event(AuditAction.CASE_STATUS_CHANGED, user=user, target_type="case", target_id=row["id"],
                     details="Awaiting Student -> In Progress (student replied)")
    return moved


def add_note(user, row, body: str) -> None:
    if not access.can_add_note(user, row):
        _deny(user, row, "add an internal note to")
    now = now_iso()
    with transaction("cases"):
        cases_repo.insert_note(row["id"], user.id, encrypt_text(body), now)
        cases_repo.insert_history(row["id"], user.id, "NOTE_ADDED", None, None, now)
        cases_repo.touch(row["id"], now)
    record_event(AuditAction.CASE_NOTE_ADDED, user=user, target_type="case", target_id=row["id"])


def change_status(user, row, new_status: str) -> None:
    if not access.can_change_status(user, row):
        _deny(user, row, "change the status of")
    try:
        case_workflow.check_transition(row["status"], new_status)
    except case_workflow.InvalidTransition:
        record_event(AuditAction.CASE_STATUS_CHANGED, user=user, outcome="failure", target_type="case", target_id=row["id"],
                     details=f"refused {row['status']} -> {new_status}")
        raise
    now = now_iso()
    event = "REOPENED" if row["status"] == "Closed" else "STATUS_CHANGED"
    with transaction("cases"):
        cases_repo.set_status(row["id"], new_status, now)
        cases_repo.insert_history(row["id"], user.id, event, row["status"], new_status, now)
    record_event(AuditAction.CASE_STATUS_CHANGED, user=user, target_type="case", target_id=row["id"],
                 details=f"{row['status']} -> {new_status}")


# ---------------------------------------------------------------- staff and admin lists

def list_for_staff(staff, status: str | None) -> list[CaseSummary]:
    return summaries(cases_repo.list_for_staff(staff.id, status))


def search(filters: dict, page: int, page_size: int):
    rows, total = cases_repo.search_cases(filters, page_size, (page - 1) * page_size)
    return summaries(rows), total


# ---------------------------------------------------------------- admin actions

def assign(admin, row, staff_id: int) -> None:
    if not access.can_assign(admin, row):
        _deny(admin, row, "assign")
    staff = users_repo.get_by_id(staff_id)
    if staff is None or staff.role != "staff" or not staff.is_active:
        raise CaseActionError("Cases can only be assigned to an active staff member.")
    if row["assigned_staff_id"] == staff_id:
        raise CaseActionError(f"This case is already assigned to {staff.full_name}.")
    now = now_iso()
    with transaction("cases"):
        cases_repo.set_assignee(row["id"], staff_id, now)
        cases_repo.insert_history(row["id"], admin.id, "ASSIGNED",
                                  str(row["assigned_staff_id"]) if row["assigned_staff_id"] else None,
                                  str(staff_id), now)
    record_event(AuditAction.CASE_ASSIGNED, user=admin, target_type="case", target_id=row["id"],
                 details=f"assigned to user {staff_id}")


def archive(admin, row) -> None:
    if not access.can_archive(admin, row):
        if admin.role == "admin":
            raise CaseActionError("Only closed cases can be archived.")
        _deny(admin, row, "archive")
    now = now_iso()
    with transaction("cases"):
        cases_repo.set_archived(row["id"], admin.id, now)
        cases_repo.insert_history(row["id"], admin.id, "ARCHIVED", "Closed", "Archived", now)
    record_event(AuditAction.CASE_ARCHIVED, user=admin, target_type="case", target_id=row["id"])


def admin_overview() -> dict:
    by_status = cases_repo.count_by_status()
    return {
        "by_status": {s: by_status.get(s, 0) for s in case_workflow.STATUSES},
        "open_total": sum(n for s, n in by_status.items() if s != "Closed"),
        "unassigned": cases_repo.count_unassigned(),
        "archived": cases_repo.count_archived(),
        "by_category": cases_repo.count_by_category(),
        "users_by_role": users_repo.count_by_role(),
        "locked_accounts": users_repo.count_locked(now_iso()),
        "staff_load": _staff_load(),
    }


def _staff_load() -> list[dict]:
    counts = cases_repo.open_count_for_staff()
    return [{"name": s.full_name, "open": counts.get(s.id, 0)} for s in users_repo.list_active_staff()]


# ---------------------------------------------------------------- data protection tasks

def export_personal_data(user) -> dict:
    """Right of access (UK GDPR Article 15): the user's own data as a dictionary.

    Students get their account, their cases and the student-visible messages.
    Internal staff notes are not included; a request for those goes to the Data
    Protection Officer, who applies any legal exemptions before releasing them.
    """
    data = {
        "generated_at": now_iso(),
        "account": {
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "student_id": user.student_number,
            "course": user.course,
            "created_at": user.created_at,
            "last_login_at": user.last_login_at,
            "two_step_login_enabled": bool(user.mfa_enabled),
        },
        "note": "Internal staff notes are not included. To request them, contact the Data Protection Officer.",
    }
    if user.role == "student":
        cases = []
        for row in cases_repo.list_for_student(user.id):
            cases.append({
                "reference": row["reference"],
                "category": row["category"],
                "title": decrypt_text(row["title_enc"]),
                "description": decrypt_text(row["description_enc"]),
                "status": row["status"],
                "archived": bool(row["is_archived"]),
                "submitted_at": row["submitted_at"],
                "updated_at": row["updated_at"],
                "messages": messages(row),
            })
        data["support_requests"] = cases
    data["account_activity"] = [dict(r) for r in audit_repo.entries_for_user(user.id)]
    record_event(AuditAction.DATA_EXPORTED, user=user, target_type="user", target_id=user.id)
    return data


def purge_expired(retention_years: int, dry_run: bool = False) -> list[str]:
    """Storage limitation: delete archived cases older than the retention period."""
    cutoff = to_iso(utc_now() - timedelta(days=365 * retention_years))
    expired = cases_repo.archived_before(cutoff)
    if dry_run:
        return [r["reference"] for r in expired]
    for row in expired:
        with transaction("cases"):
            cases_repo.delete_case(row["id"])
        record_event(AuditAction.CASE_PURGED, target_type="case", target_id=row["id"],
                     details=f"{row['reference']} deleted after the retention period")
    return [r["reference"] for r in expired]


def rotate_encryption_keys() -> int:
    """Re-encrypt every stored value with the current primary key."""
    cipher = get_cipher()
    count = 0
    with transaction("cases"):
        for table, column, row_id, token in list(cases_repo.all_encrypted_values()):
            cases_repo.replace_encrypted_value(table, column, row_id, cipher.rotate(token))
            count += 1
    with transaction("users"):
        for user_id, token in users_repo.all_mfa_secrets():
            users_repo.replace_mfa_secret_token(user_id, cipher.rotate(token))
            count += 1
    record_event(AuditAction.KEYS_ROTATED, details=f"{count} values re-encrypted")
    return count
