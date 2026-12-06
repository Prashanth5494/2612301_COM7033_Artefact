# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""SQL for users.db (accounts, roles, lockout, MFA and student profiles)."""

import json
import secrets

from ..db import get_db
from ..models import User


def new_session_token() -> str:
    """32 random bytes from the operating system's secure random source."""
    return secrets.token_hex(32)


def _one(sql: str, params) -> User | None:
    row = get_db("users").execute(sql, params).fetchone()
    return User.from_row(row) if row else None


# ---------------------------------------------------------------- lookups

def get_by_id(user_id: int) -> User | None:
    return _one("SELECT * FROM user_accounts WHERE id = ?", (user_id,))


def get_by_email(email: str) -> User | None:
    # The email column uses COLLATE NOCASE, so the match ignores upper/lower case.
    return _one("SELECT * FROM user_accounts WHERE email = ?", (email,))


def email_exists(email: str) -> bool:
    return get_db("users").execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone() is not None


def student_number_exists(student_number: str) -> bool:
    row = get_db("users").execute(
        "SELECT 1 FROM student_profiles WHERE student_number = ?", (student_number,)
    ).fetchone()
    return row is not None


def get_by_student_number(student_number: str) -> User | None:
    return _one("SELECT * FROM user_accounts WHERE student_number = ?", (student_number,))


def get_many(user_ids) -> dict[int, User]:
    """Load several users in one query.

    The ids are sent as one JSON parameter and unpacked by SQLite's json_each,
    so the SQL text never changes with the number of ids (still parameterised).
    """
    ids = sorted({int(i) for i in user_ids if i is not None})
    if not ids:
        return {}
    rows = get_db("users").execute(
        "SELECT * FROM user_accounts WHERE id IN (SELECT value FROM json_each(?))",
        (json.dumps(ids),),
    ).fetchall()
    return {row["id"]: User.from_row(row) for row in rows}


def list_users(role: str | None, active: int | None, limit: int, offset: int) -> tuple[list[User], int]:
    params = {"role": role, "active": active, "limit": limit, "offset": offset}
    db = get_db("users")
    rows = db.execute(
        """SELECT * FROM user_accounts
           WHERE (:role IS NULL OR role = :role)
             AND (:active IS NULL OR is_active = :active)
           ORDER BY role, full_name
           LIMIT :limit OFFSET :offset""",
        params,
    ).fetchall()
    total = db.execute(
        """SELECT COUNT(*) FROM users
           WHERE (:role IS NULL OR role = :role)
             AND (:active IS NULL OR is_active = :active)""",
        params,
    ).fetchone()[0]
    return [User.from_row(r) for r in rows], total


def list_active_staff() -> list[User]:
    rows = get_db("users").execute(
        "SELECT * FROM user_accounts WHERE role = 'staff' AND is_active = 1 ORDER BY full_name"
    ).fetchall()
    return [User.from_row(r) for r in rows]


def count_by_role() -> dict[str, int]:
    rows = get_db("users").execute(
        "SELECT role, COUNT(*) AS n FROM users WHERE is_active = 1 GROUP BY role"
    ).fetchall()
    return {r["role"]: r["n"] for r in rows}


def count_active_admins() -> int:
    return get_db("users").execute(
        "SELECT COUNT(*) FROM users WHERE role = 'admin' AND is_active = 1"
    ).fetchone()[0]


def count_locked(now_iso: str) -> int:
    return get_db("users").execute(
        "SELECT COUNT(*) FROM users WHERE locked_until IS NOT NULL AND locked_until > ?", (now_iso,)
    ).fetchone()[0]


# ---------------------------------------------------------------- creation

def insert_user(email: str, full_name: str, password_hash: str, role: str,
                must_change_password: bool, now: str) -> int:
    cur = get_db("users").execute(
        """INSERT INTO users (email, full_name, password_hash, role, must_change_password,
                              session_token, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (email, full_name, password_hash, role, int(must_change_password), new_session_token(), now, now),
    )
    return cur.lastrowid


def insert_student_profile(user_id: int, student_number: str, course: str) -> None:
    get_db("users").execute(
        "INSERT INTO student_profiles (user_id, student_number, course) VALUES (?, ?, ?)",
        (user_id, student_number, course),
    )


# ---------------------------------------------------------------- login state

def record_failed_login(user_id: int, max_attempts: int, lock_until_iso: str, now: str) -> tuple[int, bool]:
    """Add one failed attempt. Lock the account when the limit is reached.

    Returns (new failure count, whether the account is now locked).
    """
    db = get_db("users")
    db.execute(
        "UPDATE users SET failed_login_count = failed_login_count + 1, updated_at = ? WHERE id = ?",
        (now, user_id),
    )
    count = db.execute("SELECT failed_login_count FROM users WHERE id = ?", (user_id,)).fetchone()[0]
    locked = count >= max_attempts
    if locked:
        # Reset the counter so the user gets a fresh set of attempts after the lock ends.
        db.execute(
            "UPDATE users SET locked_until = ?, failed_login_count = 0 WHERE id = ?",
            (lock_until_iso, user_id),
        )
    return count, locked


def record_successful_login(user_id: int, now: str) -> None:
    get_db("users").execute(
        """UPDATE users SET failed_login_count = 0, locked_until = NULL,
                            last_login_at = ?, updated_at = ?
           WHERE id = ?""",
        (now, now, user_id),
    )


def unlock(user_id: int, now: str) -> None:
    get_db("users").execute(
        "UPDATE users SET failed_login_count = 0, locked_until = NULL, updated_at = ? WHERE id = ?",
        (now, user_id),
    )


def rotate_session_token(user_id: int, now: str) -> None:
    """Invalidate every existing session of this user."""
    get_db("users").execute(
        "UPDATE users SET session_token = ?, updated_at = ? WHERE id = ?",
        (new_session_token(), now, user_id),
    )


# ---------------------------------------------------------------- account changes

def update_password(user_id: int, password_hash: str, must_change: bool, now: str) -> None:
    # A new password also rotates the session token, so stolen sessions end.
    get_db("users").execute(
        """UPDATE users SET password_hash = ?, must_change_password = ?,
                            session_token = ?, updated_at = ?
           WHERE id = ?""",
        (password_hash, int(must_change), new_session_token(), now, user_id),
    )


def set_role(user_id: int, role: str, now: str) -> None:
    get_db("users").execute(
        "UPDATE users SET role = ?, session_token = ?, updated_at = ? WHERE id = ?",
        (role, new_session_token(), now, user_id),
    )


def set_active(user_id: int, active: bool, now: str) -> None:
    get_db("users").execute(
        "UPDATE users SET is_active = ?, session_token = ?, updated_at = ? WHERE id = ?",
        (int(active), new_session_token(), now, user_id),
    )


# ---------------------------------------------------------------- MFA

def store_mfa_secret(user_id: int, secret_enc: str, now: str) -> None:
    """Save a new (not yet confirmed) TOTP secret. MFA stays off until confirmed."""
    get_db("users").execute(
        """UPDATE users SET mfa_secret_enc = ?, mfa_enabled = 0, mfa_last_timestep = NULL,
                            updated_at = ?
           WHERE id = ?""",
        (secret_enc, now, user_id),
    )


def enable_mfa(user_id: int, timestep: int, now: str) -> None:
    get_db("users").execute(
        "UPDATE users SET mfa_enabled = 1, mfa_last_timestep = ?, updated_at = ? WHERE id = ?",
        (timestep, now, user_id),
    )


def set_mfa_timestep(user_id: int, timestep: int) -> None:
    get_db("users").execute("UPDATE users SET mfa_last_timestep = ? WHERE id = ?", (timestep, user_id))


def all_mfa_secrets() -> list[tuple[int, str]]:
    """Used only by the key rotation command."""
    rows = get_db("users").execute(
        "SELECT id, mfa_secret_enc FROM users WHERE mfa_secret_enc IS NOT NULL"
    ).fetchall()
    return [(r["id"], r["mfa_secret_enc"]) for r in rows]


def replace_mfa_secret_token(user_id: int, secret_enc: str) -> None:
    get_db("users").execute("UPDATE users SET mfa_secret_enc = ? WHERE id = ?", (secret_enc, user_id))


def clear_mfa(user_id: int, now: str) -> None:
    """Admin reset of two-step login (for example a lost phone). The user must
    set it up again at the next login. Existing sessions are ended."""
    get_db("users").execute(
        """UPDATE users SET mfa_enabled = 0, mfa_secret_enc = NULL, mfa_last_timestep = NULL,
                            session_token = ?, updated_at = ?
           WHERE id = ?""",
        (new_session_token(), now, user_id),
    )
