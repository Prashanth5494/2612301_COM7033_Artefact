-- PRASHANTH NENAVATH
-- STUDENT ID-2612301
-- users.db: identity and access data only.
-- Case content never lives here, so a flaw in case handling cannot reach the
-- password hashes, and a flaw here cannot read case descriptions.

CREATE TABLE IF NOT EXISTS users (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    email                TEXT    NOT NULL UNIQUE COLLATE NOCASE
                                 CHECK (length(email) BETWEEN 6 AND 254),
    full_name            TEXT    NOT NULL CHECK (length(full_name) BETWEEN 2 AND 100),
    password_hash        TEXT    NOT NULL,                    -- bcrypt, never plain text
    role                 TEXT    NOT NULL CHECK (role IN ('student', 'staff', 'admin')),
    is_active            INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    failed_login_count   INTEGER NOT NULL DEFAULT 0 CHECK (failed_login_count >= 0),
    locked_until         TEXT,                                -- UTC ISO 8601, NULL when not locked
    must_change_password INTEGER NOT NULL DEFAULT 0 CHECK (must_change_password IN (0, 1)),
    mfa_enabled          INTEGER NOT NULL DEFAULT 0 CHECK (mfa_enabled IN (0, 1)),
    mfa_secret_enc       TEXT,                                -- Fernet token, never plain text
    mfa_last_timestep    INTEGER,                             -- stops a TOTP code being reused
    session_token        TEXT    NOT NULL,                    -- rotated to end old sessions
    created_at           TEXT    NOT NULL,
    updated_at           TEXT    NOT NULL,
    last_login_at        TEXT
);

CREATE INDEX IF NOT EXISTS idx_users_role ON users (role, is_active);

-- One-to-one extension for students (scenario attributes Student ID and Course).
CREATE TABLE IF NOT EXISTS student_profiles (
    user_id        INTEGER PRIMARY KEY
                           REFERENCES users (id) ON DELETE CASCADE,
    student_number TEXT    NOT NULL UNIQUE CHECK (length(student_number) = 7),
    course         TEXT    NOT NULL CHECK (length(course) BETWEEN 2 AND 120)
);

-- Read-only view that joins a user with their student profile (if any).
-- Every account lookup uses this one view, so the column list is written once.
CREATE VIEW IF NOT EXISTS user_accounts AS
SELECT u.id, u.email, u.full_name, u.password_hash, u.role, u.is_active,
       u.failed_login_count, u.locked_until, u.must_change_password,
       u.mfa_enabled, u.mfa_secret_enc, u.mfa_last_timestep, u.session_token,
       u.created_at, u.updated_at, u.last_login_at,
       p.student_number, p.course
FROM users AS u
LEFT JOIN student_profiles AS p ON p.user_id = u.id;
