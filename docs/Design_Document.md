# Design Document

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stage | Design |
| Document ID | SSCMS-DOC-02 |
| Version | 1.0 |

## 1. Introduction

This document turns the Requirements Specification (SSCMS-DOC-01) into a secure design. It covers the architecture, the UML use case diagram, the case workflow, the database design, the data flow diagram with trust boundaries, the STRIDE threat model and the design of each security control. All diagrams were drawn in draw.io (app.diagrams.net) in black and white. The editable `.drawio` source files are kept next to the exported PNG and SVG images in `docs/diagrams/`, and the images are exported again with draw.io's own export function after any change.

## 2. Architecture

### 2.1 Layered architecture

![Figure 1: System architecture](diagrams/architecture.png)

*Figure 1: System architecture (source: `docs/diagrams/architecture.drawio`)*

The system uses the layered (tiered) architecture pattern taught in Week 4. Each layer has its own controls, so that if one control fails the next one still protects the data (defence in depth).

| Layer | Components | Main security controls |
|---|---|---|
| Presentation (client) | Browser, HTML templates (Jinja2), one CSS file, one small JavaScript file | HTTPS, CSP (no inline scripts), auto-escaping, CSRF tokens in every form, HttpOnly cookies |
| Application (business logic) | Flask app factory, route modules (`main`, `auth`, `account`, `student`, `staff`, `admin`), logic modules (`auth_service`, `user_service`, `case_service`, `case_workflow`), security modules (`access`, `sessions`, `passwords`, `crypto`, `mfa`), `audit` | Authentication, MFA, RBAC and object-level checks, workflow rules, rate limiting, input validation, safe error handling |
| Data (persistence) | Query modules (`users_repo`, `cases_repo`, `audit_repo`) and three SQLite databases | Parameterised queries, constraints, transactions, field encryption, append-only audit table |
| Infrastructure | Reverse proxy with TLS, WSGI server (waitress), environment variables for secrets, file system permissions, backups | TLS 1.2 or higher, secrets outside the code, least privilege service account |

Requests always pass through the same path: the reverse proxy terminates TLS; Flask-Talisman adds security headers and enforces HTTPS; Flask-Limiter applies rate limits; Flask-WTF checks the CSRF token; the session hooks enforce timeouts; the route decorator checks the role; the service checks object-level permission and business rules; the query module runs a parameterised query; and the audit module records the event.

### 2.2 Code structure (modular design)

The code follows the modular design taught in Week 8 (configuration, database, services, decorators and utilities in separate modules), using the Flask application factory and route modules.

| Module | Responsibility |
|---|---|
| `app/__init__.py` | Application factory `create_app()`: loads configuration, registers extensions, route modules, error handlers and CLI commands |
| `app/config.py` | Development, testing and production settings; refuses to start without secrets |
| `app/extensions.py` | Flask-Login, Flask-WTF CSRF, Flask-Limiter and Flask-Talisman objects and the CSP |
| `app/db.py`, `app/sql/*.sql` | Connections to the three databases, schema creation, transactions |
| `app/queries/` | All SQL statements, one module per database |
| `app/logic/` | Business rules: authentication, users, cases, workflow |
| `app/security/` | Password hashing and policy, field encryption, MFA, access control, session handling |
| `app/audit.py` | Recording and verifying the tamper-evident audit log |
| `app/forms/` | WTForms classes with server-side validation |
| `app/routes/` | Thin route handlers per role |
| `app/errors.py` | Error pages that do not reveal internal details |
| `app/cli.py` | Administrative commands (init database, seed demo data, verify audit, rotate keys, purge) |

Routes stay thin and call logic modules; logic modules call query modules. SQL lives only in query modules, so a reviewer can check every query in one place. Security logic lives only in `app/security/`, so the same rule is not written twice in different ways.

## 3. UML use case diagram

![Figure 2: UML use case diagram](diagrams/use_case.png)

*Figure 2: UML use case diagram (source: `docs/diagrams/use_case.drawio`)*

The diagram shows the three actors and their use cases inside the system boundary. "Log in" is included by every protected use case, and "Verify MFA code" is an extension of "Log in" for staff and administrators. "Record audit event" is included by every use case that reads or changes case or user data. The detailed use case descriptions (UC-01 to UC-07) are in the Requirements Specification.

## 4. Case workflow

![Figure 3: Case workflow](diagrams/workflow.png)

*Figure 3: Support request workflow across student, administrator and staff lanes (source: `docs/diagrams/workflow.drawio`)*

The workflow diagram shows how a support request moves between the three roles, and the status rules that the code enforces in `app/logic/case_workflow.py`:

| From | Allowed next status | Who |
|---|---|---|
| New | In Progress, Closed | Assigned staff |
| In Progress | Awaiting Student, Closed | Assigned staff |
| Awaiting Student | In Progress (also automatic when the student replies), Closed | Assigned staff, system |
| Closed | In Progress (reopen, only while not archived) | Assigned staff |
| Closed | Archived (flag, not a status) | Administrator |

Keeping the rules in one table gives consistent case management (the scenario's third problem) and prevents tampering with the status value (threat T-06), because the server rejects any transition not in the table, whatever value the browser sends.

## 5. Database design

### 5.1 Why three separate databases

The scenario asks for separate databases. The Week 8 material explains that one database is a single point of failure, and that data segregation limits what one breach can expose. The design therefore uses three SQLite databases:

| Database | Contents | Why it is separate |
|---|---|---|
| `users.db` | Accounts, roles, password hashes, MFA secrets, lockout state, student profile (student ID, course) | Identity data has different access needs from case data. An injection bug in a case query cannot reach the password hashes. |
| `cases.db` | Support cases, student-visible updates, internal staff notes, case history | Holds the special category data; all free text is encrypted. Can be backed up and retained on its own schedule. |
| `audit.db` | Audit log only | Evidence must survive problems in the other databases. Append-only triggers and a hash chain protect it. Only the audit module writes to it. |

SQLite was chosen over MongoDB because it is taught in Week 6, needs no separate server (smaller attack surface, no network port to protect), supports ACID transactions, CHECK constraints and triggers, and is fast enough for one university service. The trade-off is limited write concurrency (one writer at a time). Write-ahead logging (WAL) mode is enabled so that readers do not block the writer. Because all SQL sits in the query modules, moving one database to PostgreSQL (or the audit log to a document store such as MongoDB) later would only change those modules. This is how the design stays scalable.

Raw `sqlite3` with `?` placeholders was chosen instead of an ORM because it is the method taught in the module and it keeps every query visible for review. Parameter binding is what prevents SQL injection, and the query layer gives the same separation an ORM would.

### 5.2 Entity relationship diagram

![Figure 4: Entity relationship diagram](diagrams/er_diagram.png)

*Figure 4: Entity relationship diagram across the three databases (source: `docs/diagrams/er_diagram.drawio`)*

### 5.3 Tables, keys and constraints

**users.db**

| Table | Key columns | Constraints and notes |
|---|---|---|
| `users` | `id` PK | `email` UNIQUE (case-insensitive); `role` CHECK IN (student, staff, admin); `is_active`, `must_change_password`, `mfa_enabled` CHECK IN (0, 1); `failed_login_count` CHECK >= 0; `password_hash` NOT NULL (bcrypt); `mfa_secret_enc` (Fernet token); `session_token` NOT NULL |
| `student_profiles` | `user_id` PK and FK to `users.id` (ON DELETE CASCADE) | One-to-one with a student user; `student_number` UNIQUE, exactly 7 characters; `course` NOT NULL |

**cases.db**

| Table | Key columns | Constraints and notes |
|---|---|---|
| `support_cases` | `id` PK; `reference` UNIQUE | `category` CHECK IN (six values); `status` CHECK IN (four values); `title_enc`, `description_enc` NOT NULL (Fernet); `student_user_id` NOT NULL; `assigned_staff_id` nullable; CHECK that only Closed cases can be archived; indexes on student, staff and status |
| `case_updates` | `id` PK; `case_id` FK (CASCADE) | Student-visible messages; `author_role` CHECK IN (student, staff); `body_enc` NOT NULL |
| `staff_notes` | `id` PK; `case_id` FK (CASCADE) | Internal notes only; `body_enc` NOT NULL |
| `case_history` | `id` PK; `case_id` FK (CASCADE) | `event_type` CHECK IN (CREATED, STATUS_CHANGED, ASSIGNED, UPDATE_ADDED, NOTE_ADDED, ARCHIVED, REOPENED) |

**audit.db**

| Table | Key columns | Constraints and notes |
|---|---|---|
| `audit_log` | `id` PK; `entry_hash` UNIQUE | `outcome` CHECK IN (success, failure, denied); `prev_hash`, `entry_hash` NOT NULL; triggers block every UPDATE and DELETE |

**Relationships.** A student user has one student profile (1 to 1). A student user raises many support cases (1 to many). A staff user is assigned many cases (1 to many, optional on the case side). A case has many updates, many staff notes and many history events (1 to many). Users act in many audit entries (1 to many, optional because a failed login may have no user). Relationships inside one database are enforced by SQLite foreign keys (`PRAGMA foreign_keys = ON`). Relationships across databases (for example `support_cases.student_user_id` to `users.id`) cannot be enforced by SQLite, so they are enforced by the logic modules: a case is only created for the logged-in student, and assignment only accepts the ID of an active staff user. This is a known trade-off of physical separation, recorded in the Evaluation Report.

**How the structure supports the requirements.**

- Internal notes are in their own table (`staff_notes`) instead of a "visibility" flag on one messages table. Student pages never query this table, so a mistake in a filter cannot leak notes (BR-04, SR-04, T-11).
- Case history is separate from the audit log. History is business information shown to caseworkers; the audit log is security evidence for administrators. Mixing them would either show security data to staff or hide history from them.
- Reference numbers (`SR-YYYY-NNNNN`) are unique and meaningless outside the system, which helps when the service talks to a student by phone or letter.
- Accounts are deactivated, not deleted, so audit entries still point to a real user (accountability).
- Timestamps are stored in UTC ISO 8601 text and shown in UK local time.

### 5.4 What is encrypted, and why not everything

| Field | Encrypted | Reason |
|---|---|---|
| Case title, description, updates, staff notes | Yes (Fernet) | Highly Confidential free text that may contain special category data |
| MFA secret | Yes (Fernet) | Secret; a copied database must not let an attacker generate codes |
| Password | Hashed (bcrypt), not encrypted | Passwords only need to be checked, never read back |
| Name, email, student ID, course | No | Needed for login, searching and uniqueness checks. They are protected by access control and by sitting in a different database from the case content. Encrypting them would block UNIQUE constraints and lookups. This is a recorded trade-off. |
| Category, status, dates | No | Needed for filtering, counting and indexes; low sensitivity on their own (category is protected by access control) |

Fernet (from the `cryptography` library, taught in Week 5) uses AES-128 in CBC mode with an HMAC-SHA256 tag, so any change to a stored token is detected when it is decrypted (threat T-07). `MultiFernet` lets the service hold an old and a new key at the same time, and the `rotate-encryption-key` command re-encrypts every field with the new key. Keys come only from environment variables.

## 6. Data flow diagram and trust boundaries

![Figure 5: Data flow diagram with trust boundaries](diagrams/dfd.png)

*Figure 5: Level 1 data flow diagram with trust boundaries (source: `docs/diagrams/dfd.drawio`)*

### 6.1 Trust boundaries

| ID | Boundary | What crosses it | Controls at the boundary |
|---|---|---|---|
| TB1 | Internet / browser to application (user interface boundary) | Login details, form data, session cookie, HTML pages | TLS, HSTS, CSP and other headers, CSRF tokens, rate limits, server-side validation, output encoding, secure cookie flags |
| TB2 | Application logic to data storage | SQL queries and results, encrypted fields | Parameterised queries, query modules only, encryption before storage, constraints, file permissions on the database folder |
| TB3 | Application to secrets (environment) | Flask secret key, Fernet keys, audit HMAC key | Keys read once at start-up from environment variables, never logged, never stored in the repository |
| TB4 | Privilege boundary inside the application (student, staff and admin zones) | Requests for role-specific pages and objects | `@roles_required` on every route, object-level checks in logic modules, session token rotation when a role changes |

TB4 matters because most attacks in this system would come from users who are already logged in (a curious student, or a staff member looking at cases that are not theirs). Treating each role as a separate zone follows the "complete mediation" principle: every request is checked, not only the first one.

### 6.2 Data flows

| ID | From | To | Data | Crosses |
|---|---|---|---|---|
| DF1 | Student browser | Web application | Registration, login, support request, reply | TB1 |
| DF2 | Staff browser | Web application | Login with MFA, status change, update, internal note | TB1 |
| DF3 | Admin browser | Web application | Login with MFA, user changes, assignment, archive, audit queries | TB1 |
| DF4 | Web application | users.db | Account lookups, hashes, lockout counters | TB2 |
| DF5 | Web application | cases.db | Encrypted case data, history | TB2 |
| DF6 | Web application | audit.db | Audit entries (append only) | TB2 |
| DF7 | Environment | Web application | Keys at start-up | TB3 |
| DF8 | Web application | Application log file | Errors and security warnings without personal data | TB2 |

## 7. STRIDE threat model

STRIDE was applied to each element and data flow of the DFD, following the steps taught in Week 3 (identify assets, draw the DFD, apply STRIDE to each element, rate the threats, derive requirements). The six categories follow Microsoft's definitions, for example spoofing as using another user's authentication information and repudiation as denying an action with no way to prove otherwise (Microsoft, 2022, "STRIDE model"). The same method has been used for other web applications that hold sensitive health-related data, where each category is matched to the security property it breaks (authenticity, integrity, non-repudiation, confidentiality, availability and authorisation) (Sindala and Hasan, 2025, pp. 5 to 6). Threat IDs match the Requirements Specification.

| ID | Element or flow | STRIDE | Threat in this business process | Mitigation (security requirement) | Residual risk |
|---|---|---|---|---|---|
| T-01 | DF1, DF2 login | S | Password guessing and credential stuffing | bcrypt (SR-01), policy and common password list (SR-16), lockout after 5 failures (SR-17), rate limit (SR-21) | Low |
| T-02 | DF2, DF3 login | S | Stolen staff or admin password | TOTP MFA for staff and admins (SR-18) | Low |
| T-03 | Session cookie on TB1 | S | Hijacking, fixation, reuse after logout | Session cleared and regenerated at login; idle 20 minutes and absolute 8 hours; server-side session token rotated at logout; HttpOnly, Secure, SameSite=Lax; Flask-Login strong protection; `Cache-Control: no-store` (SR-19) | Low |
| T-04 | DF2, DF3 forms | T | CSRF makes staff change a status or an admin change a role | Synchronizer token in every form (Flask-WTF), SameSite cookies, logout by POST only (SR-10) | Low |
| T-05 | DF4, DF5 | T, I | SQL injection | Parameterised queries in query modules only; static SQL with no string building (SR-11, SR-12) | Very low |
| T-06 | DF2 status form, DF1 registration | T | Changing hidden fields or IDs (status, role, staff ID) | Allow-list choices validated on the server; workflow table; role set by the server (SR-12, SR-13) | Low |
| T-07 | cases.db file | T | Editing stored case content directly | Fernet tokens are authenticated; changes are detected on read; file permissions (SR-02) | Medium (an attacker with file access can still delete rows) |
| T-08 | All case and user actions | R | A user denies an action | Audit entry with actor, role, action, target, outcome, IP and time for every action (SR-24) | Low |
| T-09 | audit.db | R, T | Audit entries edited or removed | Append-only triggers, HMAC-SHA256 chain with a key outside the database, integrity check (SR-14) | Medium (deleting the newest entries is not detected without an external copy of the latest hash) |
| T-10 | Case pages | I | IDOR: changing the case ID in the URL | `can_view_case()` on every case request; 403 and `ACCESS_DENIED` audit (SR-03) | Very low |
| T-11 | Student case page | I | Staff notes shown to students | Separate table; student service never loads notes; test checks rendered page (SR-04) | Very low |
| T-12 | Database files and backups | I | Theft of files | Field encryption, separate databases, keys only in environment (SR-02) | Medium (names and emails are not encrypted) |
| T-13 | Pages showing free text | I | Stored XSS | Jinja2 auto-escaping, CSP `script-src 'self'`, HttpOnly cookies (SR-06) | Low |
| T-14 | Error responses, repository | I | Stack traces, debug output or committed secrets | Custom error pages, debug off, production config check, `.env` ignored (SR-08) | Low |
| T-15 | Login and registration | I | Account enumeration | Same message for unknown email, wrong password and locked account; dummy bcrypt check equalises timing; rate limits (SR-17) | Medium (registration must still refuse duplicates) |
| T-16 | TB1 | I | Interception of traffic | HTTPS enforced, HSTS, Secure cookies (SR-07) | Low |
| T-17 | TB1 | I | Clickjacking | `frame-ancestors 'none'` and `X-Frame-Options: DENY` (SR-25) | Very low |
| T-18 | Login endpoint | D | Flooding and password spraying | Flask-Limiter per address, 429 page (SR-21) | Medium (distributed attacks from many addresses) |
| T-19 | All POST routes | D | Very large request bodies | `MAX_CONTENT_LENGTH` 64 KB and field limits (SR-22) | Low |
| T-20 | Lockout feature | D | Locking a victim's account on purpose | Lockout ends after 15 minutes; admin can unlock; rate limit slows the attacker | Medium (accepted trade-off) |
| T-21 | Databases | D | Corruption or loss | Transactions, constraints, WAL, separate backups of each database (SR-15, SR-23) | Low |
| T-22 | DF1 registration | E | Registering as staff or admin | Role fixed to `student` by the service; staff and admin accounts only created by admins (SR-20) | Very low |
| T-23 | Admin and staff routes | E | Opening admin pages directly | `@roles_required` on every route, deny by default (SR-05) | Very low |
| T-24 | Staff case pages | E | Staff acting on unassigned cases or doing admin tasks | Assigned-staff check; assignment and archive are admin-only routes (SR-03, SR-05) | Low |
| T-25 | Admin user management | E | Admin removing own rights or misusing rights | Cannot change own role or deactivate self; last active admin protected; all admin actions audited and admins use MFA | Medium (a trusted admin can still misuse rights; audit makes it visible) |
| T-26 | Session after role change | E | Old session keeps old privileges | User reloaded from the database on every request; session token rotated on role change and deactivation (SR-19) | Very low |
| T-27 | Dependencies | T, E | Vulnerable library | Pinned versions, pip-audit and Bandit in CI (SR-26) | Low |

## 8. Security control design

Each control below is justified against the threats it handles. Where a third-party library is used, the reason is given.

### 8.1 Password storage and policy (T-01, T-12)

- `bcrypt` with a work factor of 12 (configurable) and a random salt per password, as taught in Weeks 5 and 8. bcrypt is deliberately slow, so a stolen hash is expensive to crack.
- bcrypt only uses the first 72 bytes of a password, so the policy caps passwords at 64 characters and the code also rejects anything over 72 bytes, as the OWASP Password Storage Cheat Sheet advises (OWASP Cheat Sheet Series Team, 2026a, "Input Limits of bcrypt").
- The policy follows current guidance that length and a blocklist matter more than forced symbol rules: at least 12 characters, not in a list of common passwords, and not containing the user's email name or student ID.
- When an email is unknown, the login still runs a bcrypt check against a dummy hash, so the response time does not reveal whether the account exists (T-15).

### 8.2 Account lockout and rate limiting (T-01, T-18, T-20)

- Five consecutive failures (password or MFA code) lock the account for 15 minutes, as in the Week 3 use case example. The lock expires on its own, and an admin can unlock early, so a deliberate lockout causes only a short denial of service.
- Flask-Limiter limits login, registration and MFA requests per client address (for example 10 login attempts a minute). This stops a single client from spraying passwords across many accounts, which per-account lockout alone would not catch. Storage is in memory for one server and can be pointed at Redis when there are several servers.

### 8.3 Multi-factor authentication (T-02)

- Staff and admin accounts must use TOTP (RFC 6238) codes from an authenticator app, created with PyOTP. On first login the user scans a QR code (served as a PNG from the server, so no inline script is needed) and confirms one code before MFA is switched on.
- The secret is stored encrypted with Fernet. The last accepted time step is stored, so a code cannot be used twice (replay protection).
- MFA is optional for students so that the service stays easy to use for the large student group, but they can switch it on from their account page.

### 8.4 Session management (T-03, T-26)

- Flask-Login manages the logged-in user. At login the old session is cleared before the new one is created (prevents fixation), and the session is marked permanent with a 20-minute idle lifetime. A `before_request` hook also checks the last activity time and the login time on the server, so the 20-minute idle and 8-hour absolute limits cannot be bypassed by keeping an old cookie.
- Flask stores the session in a signed cookie. A signed cookie normally stays valid after logout if someone has copied it. To close this gap, every user has a random `session_token` that is part of the identity stored in the session. The token is rotated at logout, password change, role change and deactivation, and the user loader rejects a session whose token no longer matches. Logout therefore really ends the session on the server side.
- Cookies are `HttpOnly`, `Secure` (production) and `SameSite=Lax`. In production the cookie is named `__Host-sscms_session`; the `__Host-` prefix makes browsers accept it only with `Secure`, `Path=/` and no `Domain`, as NIST recommends for session cookies (Temoshok et al., 2025, sec. 5.1.1). Authenticated pages are sent with `Cache-Control: no-store`, so the browser back button on a shared computer does not show case data after logout.
- The timeouts follow the OWASP guidance of 15 to 30 minutes idle and 4 to 8 hours in total for this level of risk (OWASP Cheat Sheet Series Team, 2026b, "Session Expiration").
- Flask-Login "strong" session protection drops the session if the client address or browser changes.

### 8.5 Authorisation (T-10, T-11, T-22 to T-26)

- Deny by default: every route in the `student` and `staff` route modules has `@login_required` and `@roles_required(...)`, and the `admin` route module has one `before_request` guard that applies the same two checks to every admin route, so a new admin page cannot be added without protection. This follows the OWASP advice to deny by default and to check permissions on every request through application-wide mechanisms (OWASP Cheat Sheet Series Team, 2026e, "Deny by Default" and "Validate the Permissions on Every Request").
- Object-level checks: case routes load the case through `case_service.get_case_for(user, case_id)`, which calls `access.can_view_case()`. Students may open only their own cases, staff only cases assigned to them, admins all cases. A failed check returns 403 and writes an `ACCESS_DENIED` audit entry. A 403 page (rather than a 404) was chosen so that the demonstration and the audit trail clearly show the attempt; case IDs are not secret, and the security comes from the check, not from hiding the number.
- The current user is loaded from `users.db` on every request, so a role change takes effect at once.

### 8.6 CSRF protection (T-04)

Flask-WTF adds a secret, session-bound token to every form and rejects any POST without a valid token with a 400 page and a `CSRF_REJECTED` audit entry. This is the synchronizer token pattern, and using the framework's built-in protection is the first recommendation of the OWASP CSRF guidance (OWASP Cheat Sheet Series Team, 2026c, "Introduction"). Logout is a POST form, so another site cannot log a user out. SameSite cookies add a second layer.

### 8.7 Input validation and output encoding (T-05, T-06, T-13)

- WTForms validates every field on the server: types, lengths, allow-listed choices (category, status, role, staff ID), email format and the student ID pattern. Client-side `required` and `maxlength` attributes only help the user; the server never trusts them.
- Jinja2 auto-escaping encodes all output. The `|safe` filter is not used on any user data.
- The CSP allows scripts, styles and images only from the application itself, so even an injected `<script>` tag would not run.

### 8.8 Field encryption and key management (T-07, T-12)

Described in section 5.4. Keys are generated with `python -m app.security.keygen`, kept only in the environment, and rotated with the `rotate-encryption-key` command.

### 8.9 Tamper-evident audit log (T-08, T-09)

- `app/audit.py` writes one row per event to `audit.db` inside an immediate transaction, so two requests cannot create two entries with the same previous hash.
- Each row stores `prev_hash` and `entry_hash = HMAC-SHA256(audit key, prev_hash + canonical JSON of the row)`. Changing, inserting or removing a row in the middle breaks the chain, and the attacker cannot rebuild the chain without the audit key, which is not stored in the database.
- SQLite triggers abort any UPDATE or DELETE on `audit_log`.
- The admin "Verify integrity" button and the `verify-audit` command recompute the whole chain.
- Each entry records when, where, who and what, and entries never contain passwords, MFA codes or case text, following the OWASP Logging Cheat Sheet (OWASP Cheat Sheet Series Team, 2026f, "Event attributes" and "Data to exclude"). OWASP Top 10:2025 also names append-only database tables as an integrity control for audit trails (OWASP Foundation, 2025d, "How to prevent").

### 8.10 Security headers and HTTPS (T-13, T-16, T-17)

Flask-Talisman sets, on every response: `Content-Security-Policy` (`default-src 'self'`, `script-src 'self'`, `style-src 'self'`, `img-src 'self'`, `object-src 'none'`, `base-uri 'none'`, `form-action 'self'`, `frame-ancestors 'none'`), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, a restrictive `Permissions-Policy`, and in production `Strict-Transport-Security` with a redirect from HTTP to HTTPS. Using one library for this keeps the policy in one place instead of headers spread across routes, and Flask's own documentation points to Flask-Talisman for this purpose (Pallets, n.d., "Security Headers"). The application also sends `X-Robots-Tag: noindex, nofollow`, and in production the `TRUSTED_HOSTS` setting rejects requests for any other host name.

### 8.11 Error handling and logging (T-14)

Custom handlers for 400, 403, 404, 405, 413, 429 and 500 show friendly pages with no stack traces. Debug mode is never on outside development. The Python `logging` module writes to a rotating file; messages describe the event (for example "database error while saving case") without personal data or secrets, following the Week 5 "do and don't" list.

### 8.12 Secrets management (T-14)

Secrets live in a `.env` file (loaded with `python-dotenv`) or real environment variables in production. The repository contains only `.env.example`. The production configuration refuses to start if a secret is missing or too short (fail securely), so the application cannot run with a default key by accident.

### 8.13 Third-party security libraries and rationale

| Library | Problem it solves | Why a library instead of custom code |
|---|---|---|
| Flask-Login | Session-based login state, `login_required`, session protection | Mature and widely reviewed; avoids writing session logic by hand |
| Flask-WTF / WTForms | CSRF tokens and server-side validation | Correct token handling is easy to get wrong; integrates with every form |
| Flask-Limiter | Rate limiting | Supports shared storage (Redis) for scaling |
| Flask-Talisman | Security headers, CSP, HTTPS redirect, HSTS | One policy for every response |
| bcrypt | Adaptive password hashing | Taught in the module; well-tested implementation |
| cryptography (Fernet) | Authenticated encryption and key rotation | Taught in the module; avoids building encryption from primitives |
| PyOTP | TOTP generation and checking | Standard RFC 6238 implementation |

## 9. User interface design

- **Page map:** public pages (home, privacy notice, login, register); account pages (profile, password, MFA, data download); student pages (my requests, new request, case detail); staff pages (caseload, case detail); admin pages (dashboard, all cases, case detail, users, user detail, new user, audit log).
- **Layout:** a header with the service name and role-specific navigation, a main content area with cards and tables, and a footer with the privacy notice link. Each role sees only its own menu.
- **Feedback:** every action shows a success or error message in a live region; forms show errors next to the field.
- **Status colours:** each status has its own badge colour and text label, so meaning never depends on colour alone.
- **Internal notes** are shown in a separate, clearly labelled panel ("Internal: not visible to the student") so staff do not paste private information into student-visible updates by mistake.
- **Accessibility:** semantic HTML, labels on every field, a "skip to content" link, visible focus outline, colour contrast of at least 4.5:1 and a layout that works on phones.
- **No inline JavaScript:** one small script file (mobile menu and character counters) keeps the strict CSP possible.

## 10. Design decisions and alternatives considered

| Decision | Alternatives | Reason for the choice |
|---|---|---|
| Three SQLite databases | One database; MongoDB | Taught method; data segregation (Week 8); no server to secure; clear upgrade path |
| Raw `sqlite3` with query modules | SQLAlchemy ORM | Taught in Week 6; every query visible for review |
| bcrypt | Argon2id; PBKDF2 | Taught in the module and still approved at cost 10 or more; OWASP now prefers Argon2id (OWASP Cheat Sheet Series Team, 2026a), so a migration is planned (Evaluation Report) |
| Fernet field encryption | SQLCipher (whole-file encryption); AES-GCM by hand | Taught library; authenticated; key rotation built in; whole-file encryption needs native builds and would not protect data from a compromised application anyway. ASVS 5.0.0 rates Fernet's AES-128-CBC as legacy, so AES-256-GCM is the planned upgrade (OWASP Foundation, 2025i, Appendix C) |
| Signed cookie session plus server-side token | Server-side session store (Redis) | Simple deployment; the rotating token gives server-side logout without extra infrastructure |
| 403 for denied case access | 404 to hide existence | Clear feedback and audit; IDs are not secret, the check is the control |
| Separate `staff_notes` table | Visibility flag on one table | A filter mistake cannot leak notes |
| TOTP MFA for staff and admins | Email codes; SMS | No email service in scope; TOTP works offline and resists SIM swap |
| Time-limited lockout plus rate limit | CAPTCHA | No third-party tracking; works without JavaScript; accessible |
| Admins do not do casework | Admins with full rights | Separation of duties; admins oversee, staff handle cases |

## References

Microsoft (2022) *Microsoft Threat Modeling Tool threats*. Microsoft Learn. Available at: https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026a) *Password Storage Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026b) *Session Management Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026c) *Cross-Site Request Forgery Prevention Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026e) *Authorization Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026f) *Logging Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Foundation (2025d) *A09:2025 Security Logging and Alerting Failures*. Available at: https://top10.owasp.org/2025/A09_2025-Security_Logging_and_Alerting_Failures/ (Accessed: 6 December 2026).

OWASP Foundation (2025i) *OWASP Application Security Verification Standard 5.0.0*. Available at: https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en (Accessed: 6 December 2026).

Pallets (n.d.) *Security Considerations*. Flask Documentation (3.1.x). Available at: https://flask.palletsprojects.com/en/stable/web-security/ (Accessed: 6 December 2026).

Sindala, B.M. and Hasan, R. (2025) 'Security analysis and threat modeling of research management applications [Extended version]', *arXiv preprint* arXiv:2510.03407. Extended version of a paper in SoutheastCon 2025, Concord, NC, USA, pp. 782-787. Available at: https://arxiv.org/abs/2510.03407 (Accessed: 6 December 2026).

Temoshok, D., Fenton, J., Choong, Y.-Y., Lefkovitz, N., Regenscheid, A., Galluzzo, R. and Richer, J. (2025) *Digital Identity Guidelines: Authentication and Authenticator Management*. NIST Special Publication 800-63B-4. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://pages.nist.gov/800-63-4/sp800-63b.html (Accessed: 6 December 2026).
