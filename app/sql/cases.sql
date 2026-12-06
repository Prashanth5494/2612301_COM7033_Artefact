-- PRASHANTH NENAVATH
-- STUDENT ID-2612301
-- cases.db: support requests and everything written about them.
-- All free text columns end in _enc and hold Fernet tokens (encrypted at rest).
-- student_user_id, assigned_staff_id and author ids point to users.db. SQLite
-- cannot enforce foreign keys across files, so the logic modules check them.

CREATE TABLE IF NOT EXISTS support_cases (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    reference         TEXT UNIQUE
                           CHECK (reference IS NULL
                                  OR reference GLOB 'SR-[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]'),
    student_user_id   INTEGER NOT NULL,
    category          TEXT    NOT NULL
                           CHECK (category IN ('Academic', 'Financial', 'Wellbeing',
                                               'Disability', 'Accommodation', 'Other')),
    title_enc         TEXT    NOT NULL,
    description_enc   TEXT    NOT NULL,
    status            TEXT    NOT NULL DEFAULT 'New'
                           CHECK (status IN ('New', 'In Progress', 'Awaiting Student', 'Closed')),
    assigned_staff_id INTEGER,
    is_archived       INTEGER NOT NULL DEFAULT 0 CHECK (is_archived IN (0, 1)),
    archived_at       TEXT,
    archived_by       INTEGER,
    submitted_at      TEXT    NOT NULL,
    updated_at        TEXT    NOT NULL,
    closed_at         TEXT,
    -- Business rule written into the database as a second line of defence:
    -- only a Closed case may be archived.
    CHECK (is_archived = 0 OR status = 'Closed')
);

CREATE INDEX IF NOT EXISTS idx_cases_student ON support_cases (student_user_id);
CREATE INDEX IF NOT EXISTS idx_cases_staff   ON support_cases (assigned_staff_id, is_archived, status);
CREATE INDEX IF NOT EXISTS idx_cases_status  ON support_cases (is_archived, status);

-- Messages the student can see (from the student or from staff).
CREATE TABLE IF NOT EXISTS case_updates (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id        INTEGER NOT NULL REFERENCES support_cases (id) ON DELETE CASCADE,
    author_user_id INTEGER NOT NULL,
    author_role    TEXT    NOT NULL CHECK (author_role IN ('student', 'staff')),
    body_enc       TEXT    NOT NULL,
    created_at     TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_updates_case ON case_updates (case_id);

-- Internal staff notes live in their own table on purpose. Student pages never
-- query this table, so a mistake in a filter can never leak a note.
CREATE TABLE IF NOT EXISTS staff_notes (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id        INTEGER NOT NULL REFERENCES support_cases (id) ON DELETE CASCADE,
    author_user_id INTEGER NOT NULL,
    body_enc       TEXT    NOT NULL,
    created_at     TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_notes_case ON staff_notes (case_id);

-- Business history of the case (shown to caseworkers). Security evidence goes
-- to the separate audit database instead.
CREATE TABLE IF NOT EXISTS case_history (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id       INTEGER NOT NULL REFERENCES support_cases (id) ON DELETE CASCADE,
    actor_user_id INTEGER,                          -- NULL for automatic system changes
    event_type    TEXT    NOT NULL
                       CHECK (event_type IN ('CREATED', 'STATUS_CHANGED', 'ASSIGNED',
                                             'UPDATE_ADDED', 'NOTE_ADDED', 'ARCHIVED', 'REOPENED')),
    from_value    TEXT,
    to_value      TEXT,
    created_at    TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_history_case ON case_history (case_id);
