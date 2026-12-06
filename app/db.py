# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Connections to the three SQLite databases.

We follow the sqlite3 approach taught in Week 6 (connect, cursor, parameterised
"?" queries, commit, close) but wrap it so that:

* each request opens a connection only when it needs one, and closes it at the end
* foreign keys are always switched on (SQLite has them off by default)
* every write runs inside an explicit transaction, so a half-finished change is
  rolled back instead of leaving bad data behind
"""

import os
import sqlite3
from contextlib import contextmanager
from importlib import resources

from flask import current_app, g

# Logical name -> config key holding the file name. Keeping the three names in
# one place means no other module needs to know where the files live.
DATABASES = {
    "users": "USERS_DB_NAME",
    "cases": "CASES_DB_NAME",
    "audit": "AUDIT_DB_NAME",
}


def database_path(app, name: str) -> str:
    """Full path of one database file (DATA_DIR if set, otherwise instance/)."""
    folder = app.config.get("DATA_DIR") or app.instance_path
    return os.path.join(folder, app.config[DATABASES[name]])


def _connect(path: str) -> sqlite3.Connection:
    # isolation_level=None puts sqlite3 in autocommit mode, so transactions
    # start only when we say BEGIN. This avoids hidden, long-running transactions.
    conn = sqlite3.connect(path, isolation_level=None, timeout=10)
    conn.row_factory = sqlite3.Row  # rows behave like dictionaries: row["email"]
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def get_db(name: str) -> sqlite3.Connection:
    """Return the connection for this request, opening it the first time."""
    if name not in DATABASES:
        raise ValueError(f"Unknown database: {name}")
    if "_dbs" not in g:
        g._dbs = {}
    if name not in g._dbs:
        g._dbs[name] = _connect(database_path(current_app, name))
    return g._dbs[name]


def close_dbs(_exc=None) -> None:
    """Close every connection opened during the request (called by Flask)."""
    dbs = g.pop("_dbs", {})
    for conn in dbs.values():
        conn.close()


@contextmanager
def transaction(name: str):
    """Run a group of writes as one unit.

    BEGIN IMMEDIATE takes the write lock at the start, so two requests cannot
    interleave their changes. If anything inside raises an error, everything
    is rolled back and the error is passed on.
    """
    conn = get_db(name)
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def _read_schema(name: str) -> str:
    return resources.files("app.schema").joinpath(f"{name}.sql").read_text(encoding="utf-8")


def init_schema(app) -> None:
    """Create the tables, indexes and triggers in all three databases.

    The SQL files only use CREATE ... IF NOT EXISTS, so running this again on
    an existing system is safe and does not touch the data.
    """
    folder = app.config.get("DATA_DIR") or app.instance_path
    os.makedirs(folder, exist_ok=True)
    for name in DATABASES:
        path = database_path(app, name)
        conn = _connect(path)
        try:
            # WAL mode lets readers continue while one writer is saving, which
            # keeps pages responsive when several staff work at the same time.
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(_read_schema(name))
        finally:
            conn.close()
        if os.name == "posix":
            # Only the service account may read or write the database files.
            # (On Windows the folder permissions are set as described in the
            # Deployment Guide instead.)
            os.chmod(path, 0o600)


def init_app(app) -> None:
    app.teardown_appcontext(close_dbs)
