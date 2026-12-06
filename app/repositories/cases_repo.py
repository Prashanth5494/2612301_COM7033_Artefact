# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""SQL for cases.db (support cases, updates, internal notes and history).

The repository only stores and fetches rows. Encrypting and decrypting the
*_enc columns, and deciding who may see what, happen in the service layer.
"""

from ..db import get_db

# ---------------------------------------------------------------- cases


def insert_case(student_id: int, category: str, title_enc: str, description_enc: str, now: str) -> tuple[int, str]:
    """Create a case and give it a readable reference such as SR-2026-00012.

    Must be called inside transaction("cases") so the insert and the reference
    update are saved together or not at all.
    """
    db = get_db("cases")
    cur = db.execute(
        """INSERT INTO support_cases (student_user_id, category, title_enc, description_enc,
                                      status, submitted_at, updated_at)
           VALUES (?, ?, ?, ?, 'New', ?, ?)""",
        (student_id, category, title_enc, description_enc, now, now),
    )
    case_id = cur.lastrowid
    reference = f"SR-{now[:4]}-{case_id:05d}"
    db.execute("UPDATE support_cases SET reference = ? WHERE id = ?", (reference, case_id))
    return case_id, reference


def get_case(case_id: int):
    return get_db("cases").execute("SELECT * FROM support_cases WHERE id = ?", (case_id,)).fetchone()


def list_for_student(student_id: int):
    return get_db("cases").execute(
        """SELECT * FROM support_cases WHERE student_user_id = ?
           ORDER BY is_archived, updated_at DESC, id DESC""",
        (student_id,),
    ).fetchall()


def list_for_staff(staff_id: int, status: str | None):
    return get_db("cases").execute(
        """SELECT * FROM support_cases
           WHERE assigned_staff_id = :staff AND is_archived = 0
             AND (:status IS NULL OR status = :status)
           ORDER BY CASE status WHEN 'New' THEN 0 WHEN 'In Progress' THEN 1
                                WHEN 'Awaiting Student' THEN 2 ELSE 3 END,
                    updated_at DESC""",
        {"staff": staff_id, "status": status},
    ).fetchall()


# The admin filter uses fixed queries. Each filter is switched off by passing
# NULL, so the SQL text never depends on what the user typed.
_SEARCH_SQL = """
SELECT * FROM support_cases
WHERE is_archived = :archived
  AND (:status IS NULL OR status = :status)
  AND (:category IS NULL OR category = :category)
  AND (:student_id IS NULL OR student_user_id = :student_id)
  AND (:reference IS NULL OR reference = :reference)
  AND (:assign_mode = 'any'
       OR (:assign_mode = 'none' AND assigned_staff_id IS NULL)
       OR (:assign_mode = 'staff' AND assigned_staff_id = :staff_id))
ORDER BY updated_at DESC, id DESC
LIMIT :limit OFFSET :offset
"""

_SEARCH_COUNT_SQL = """
SELECT COUNT(*) FROM support_cases
WHERE is_archived = :archived
  AND (:status IS NULL OR status = :status)
  AND (:category IS NULL OR category = :category)
  AND (:student_id IS NULL OR student_user_id = :student_id)
  AND (:reference IS NULL OR reference = :reference)
  AND (:assign_mode = 'any'
       OR (:assign_mode = 'none' AND assigned_staff_id IS NULL)
       OR (:assign_mode = 'staff' AND assigned_staff_id = :staff_id))
"""


def search_cases(filters: dict, limit: int, offset: int):
    params = {
        "archived": int(bool(filters.get("archived"))),
        "status": filters.get("status"),
        "category": filters.get("category"),
        "student_id": filters.get("student_id"),
        "reference": filters.get("reference"),
        "assign_mode": filters.get("assign_mode", "any"),
        "staff_id": filters.get("staff_id"),
        "limit": limit,
        "offset": offset,
    }
    db = get_db("cases")
    rows = db.execute(_SEARCH_SQL, params).fetchall()
    total = db.execute(_SEARCH_COUNT_SQL, params).fetchone()[0]
    return rows, total


def set_status(case_id: int, status: str, now: str) -> None:
    # closed_at is set when a case closes and cleared if it is reopened.
    get_db("cases").execute(
        """UPDATE support_cases
           SET status = :status, updated_at = :now,
               closed_at = CASE WHEN :status = 'Closed' THEN :now ELSE NULL END
           WHERE id = :id""",
        {"status": status, "now": now, "id": case_id},
    )


def set_assignee(case_id: int, staff_id: int, now: str) -> None:
    get_db("cases").execute(
        "UPDATE support_cases SET assigned_staff_id = ?, updated_at = ? WHERE id = ?",
        (staff_id, now, case_id),
    )


def set_archived(case_id: int, admin_id: int, now: str) -> None:
    get_db("cases").execute(
        """UPDATE support_cases SET is_archived = 1, archived_at = ?, archived_by = ?, updated_at = ?
           WHERE id = ? AND status = 'Closed'""",
        (now, admin_id, now, case_id),
    )


def touch(case_id: int, now: str) -> None:
    """Record activity on the case (scenario attribute Last Updated Date)."""
    get_db("cases").execute("UPDATE support_cases SET updated_at = ? WHERE id = ?", (now, case_id))


# ---------------------------------------------------------------- updates, notes, history

def insert_update(case_id: int, author_id: int, author_role: str, body_enc: str, now: str) -> None:
    get_db("cases").execute(
        """INSERT INTO case_updates (case_id, author_user_id, author_role, body_enc, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (case_id, author_id, author_role, body_enc, now),
    )


def list_updates(case_id: int):
    return get_db("cases").execute(
        "SELECT * FROM case_updates WHERE case_id = ? ORDER BY created_at, id", (case_id,)
    ).fetchall()


def insert_note(case_id: int, author_id: int, body_enc: str, now: str) -> None:
    get_db("cases").execute(
        "INSERT INTO staff_notes (case_id, author_user_id, body_enc, created_at) VALUES (?, ?, ?, ?)",
        (case_id, author_id, body_enc, now),
    )


def list_notes(case_id: int):
    return get_db("cases").execute(
        "SELECT * FROM staff_notes WHERE case_id = ? ORDER BY created_at, id", (case_id,)
    ).fetchall()


def insert_history(case_id: int, actor_id: int | None, event_type: str,
                   from_value: str | None, to_value: str | None, now: str) -> None:
    get_db("cases").execute(
        """INSERT INTO case_history (case_id, actor_user_id, event_type, from_value, to_value, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (case_id, actor_id, event_type, from_value, to_value, now),
    )


def list_history(case_id: int):
    return get_db("cases").execute(
        "SELECT * FROM case_history WHERE case_id = ? ORDER BY created_at, id", (case_id,)
    ).fetchall()


# ---------------------------------------------------------------- figures for dashboards

def count_by_status(staff_id: int | None = None) -> dict[str, int]:
    rows = get_db("cases").execute(
        """SELECT status, COUNT(*) AS n FROM support_cases
           WHERE is_archived = 0 AND (:staff IS NULL OR assigned_staff_id = :staff)
           GROUP BY status""",
        {"staff": staff_id},
    ).fetchall()
    return {r["status"]: r["n"] for r in rows}


def count_unassigned() -> int:
    return get_db("cases").execute(
        "SELECT COUNT(*) FROM support_cases WHERE assigned_staff_id IS NULL AND is_archived = 0"
    ).fetchone()[0]


def count_archived() -> int:
    return get_db("cases").execute("SELECT COUNT(*) FROM support_cases WHERE is_archived = 1").fetchone()[0]


def count_by_category() -> dict[str, int]:
    rows = get_db("cases").execute(
        "SELECT category, COUNT(*) AS n FROM support_cases WHERE is_archived = 0 GROUP BY category"
    ).fetchall()
    return {r["category"]: r["n"] for r in rows}


def open_count_for_staff() -> dict[int, int]:
    rows = get_db("cases").execute(
        """SELECT assigned_staff_id, COUNT(*) AS n FROM support_cases
           WHERE is_archived = 0 AND status != 'Closed' AND assigned_staff_id IS NOT NULL
           GROUP BY assigned_staff_id"""
    ).fetchall()
    return {r["assigned_staff_id"]: r["n"] for r in rows}


# ---------------------------------------------------------------- retention and key rotation

def archived_before(cutoff_iso: str):
    return get_db("cases").execute(
        "SELECT id, reference FROM support_cases WHERE is_archived = 1 AND archived_at < ?",
        (cutoff_iso,),
    ).fetchall()


def delete_case(case_id: int) -> None:
    # ON DELETE CASCADE removes the updates, notes and history of the case too.
    get_db("cases").execute("DELETE FROM support_cases WHERE id = ? AND is_archived = 1", (case_id,))


def all_encrypted_values():
    """Yield (table, column, row id, token) for every encrypted value."""
    db = get_db("cases")
    for row in db.execute("SELECT id, title_enc, description_enc FROM support_cases").fetchall():
        yield "support_cases", "title_enc", row["id"], row["title_enc"]
        yield "support_cases", "description_enc", row["id"], row["description_enc"]
    for row in db.execute("SELECT id, body_enc FROM case_updates").fetchall():
        yield "case_updates", "body_enc", row["id"], row["body_enc"]
    for row in db.execute("SELECT id, body_enc FROM staff_notes").fetchall():
        yield "staff_notes", "body_enc", row["id"], row["body_enc"]


# Fixed statements for re-encryption; the table and column names come from this
# dictionary only, never from user input.
_REENCRYPT_SQL = {
    ("support_cases", "title_enc"): "UPDATE support_cases SET title_enc = ? WHERE id = ?",
    ("support_cases", "description_enc"): "UPDATE support_cases SET description_enc = ? WHERE id = ?",
    ("case_updates", "body_enc"): "UPDATE case_updates SET body_enc = ? WHERE id = ?",
    ("staff_notes", "body_enc"): "UPDATE staff_notes SET body_enc = ? WHERE id = ?",
}


def replace_encrypted_value(table: str, column: str, row_id: int, token: str) -> None:
    get_db("cases").execute(_REENCRYPT_SQL[(table, column)], (token, row_id))
