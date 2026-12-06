-- PRASHANTH NENAVATH
-- STUDENT ID-2612301
-- audit.db: security evidence only (who did what, when, and the result).
-- Each row carries the hash of the row before it (prev_hash) and its own
-- HMAC (entry_hash). Editing or removing a row in the middle breaks the chain.

CREATE TABLE IF NOT EXISTS audit_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    occurred_at   TEXT    NOT NULL,
    actor_user_id INTEGER,                 -- NULL when nobody is logged in (e.g. failed login)
    actor_role    TEXT,
    actor_label   TEXT,                    -- email at the time, or the email that was tried
    action        TEXT    NOT NULL,
    target_type   TEXT,
    target_id     TEXT,
    outcome       TEXT    NOT NULL CHECK (outcome IN ('success', 'failure', 'denied')),
    ip_address    TEXT,
    details       TEXT,                    -- short, never passwords, codes or case text
    prev_hash     TEXT    NOT NULL,
    entry_hash    TEXT    NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_audit_time   ON audit_log (occurred_at);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log (action);
CREATE INDEX IF NOT EXISTS idx_audit_actor  ON audit_log (actor_user_id);

-- The audit trail is append-only. These triggers stop the application (or a
-- careless manual query) from changing or deleting evidence.
CREATE TRIGGER IF NOT EXISTS audit_log_no_update
BEFORE UPDATE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'audit_log is append-only');
END;

CREATE TRIGGER IF NOT EXISTS audit_log_no_delete
BEFORE DELETE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'audit_log is append-only');
END;
