# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""SQL for audit.db. Rows can only be added and read; triggers block changes."""

from ..db import get_db

GENESIS_HASH = "0" * 64  # "previous hash" for the very first entry


def last_hash() -> str:
    row = get_db("audit").execute("SELECT entry_hash FROM audit_log ORDER BY id DESC LIMIT 1").fetchone()
    return row["entry_hash"] if row else GENESIS_HASH


def insert_entry(entry: dict) -> int:
    cur = get_db("audit").execute(
        """INSERT INTO audit_log (occurred_at, actor_user_id, actor_role, actor_label, action,
                                  target_type, target_id, outcome, ip_address, details,
                                  prev_hash, entry_hash)
           VALUES (:occurred_at, :actor_user_id, :actor_role, :actor_label, :action,
                   :target_type, :target_id, :outcome, :ip_address, :details,
                   :prev_hash, :entry_hash)""",
        entry,
    )
    return cur.lastrowid


_LIST_SQL = """
SELECT * FROM audit_log
WHERE (:action IS NULL OR action = :action)
  AND (:outcome IS NULL OR outcome = :outcome)
  AND (:actor IS NULL OR actor_label LIKE :actor ESCAPE '\\')
  AND (:date_from IS NULL OR occurred_at >= :date_from)
  AND (:date_to IS NULL OR occurred_at < :date_to)
ORDER BY id DESC
LIMIT :limit OFFSET :offset
"""

_COUNT_SQL = """
SELECT COUNT(*) FROM audit_log
WHERE (:action IS NULL OR action = :action)
  AND (:outcome IS NULL OR outcome = :outcome)
  AND (:actor IS NULL OR actor_label LIKE :actor ESCAPE '\\')
  AND (:date_from IS NULL OR occurred_at >= :date_from)
  AND (:date_to IS NULL OR occurred_at < :date_to)
"""


def _like_contains(text: str | None) -> str | None:
    """Turn user text into a safe LIKE pattern. % and _ typed by the user are
    escaped, so they are matched literally instead of acting as wildcards."""
    if not text:
        return None
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def list_entries(filters: dict, limit: int, offset: int):
    params = {
        "action": filters.get("action"),
        "outcome": filters.get("outcome"),
        "actor": _like_contains(filters.get("actor")),
        "date_from": filters.get("date_from"),
        "date_to": filters.get("date_to"),
        "limit": limit,
        "offset": offset,
    }
    db = get_db("audit")
    rows = db.execute(_LIST_SQL, params).fetchall()
    total = db.execute(_COUNT_SQL, params).fetchone()[0]
    return rows, total


def recent(limit: int = 8):
    return get_db("audit").execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def all_in_order():
    """Every row from the first to the last (used to verify the hash chain)."""
    return get_db("audit").execute("SELECT * FROM audit_log ORDER BY id").fetchall()


def distinct_actions() -> list[str]:
    rows = get_db("audit").execute("SELECT DISTINCT action FROM audit_log ORDER BY action").fetchall()
    return [r["action"] for r in rows]


def entries_for_user(user_id: int):
    return get_db("audit").execute(
        "SELECT occurred_at, action, target_type, target_id, outcome, ip_address FROM audit_log "
        "WHERE actor_user_id = ? ORDER BY id",
        (user_id,),
    ).fetchall()
