# Test Plan

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stage | Testing |
| Document ID | SSCMS-DOC-04 |
| Version | 1.0 |

## 1. Purpose

This plan explains how the system is tested to show that it does what the Requirements Specification asks (functional requirements) and that its security controls really stop the threats in the STRIDE model (security requirements). It follows the testing levels taught in Week 9 (unit, integration, system or end-to-end, user acceptance and non-functional security testing) and the NIST SSDF practices PW.7 (review and analyse code) and PW.8 (test executable code) (Souppaya, Scarfone and Dodson, 2022, pp. 14 to 15).

## 2. Scope

**In scope:** all Flask routes, logic modules, query modules and security modules; the three databases; the command-line tasks; the user interface in a real browser; third-party dependencies (vulnerability scan); the source code (static analysis).

**Out of scope for this version:** load and stress testing at scale, external penetration testing by an independent tester, dynamic scanning with OWASP ZAP, and testing of the production reverse proxy (TLS configuration). These are listed as limitations in the Test Report and as improvements in the Evaluation Report.

## 3. Test levels and approach

| Level | What is tested | Tool | Location |
|---|---|---|---|
| Unit (TC-U) | One function or class at a time: encryption, hashing, password policy, MFA, form validation, workflow table, access policy, audit chain, database constraints, configuration, helpers | pytest | `tests/unit/` |
| Integration (TC-I) | Routes, logic modules and the three real SQLite databases working together through the Flask test client, with CSRF switched on | pytest, Flask test client | `tests/integration/` |
| Security (TC-S) | One or more tests for every STRIDE threat T-01 to T-27, written as attacks (forged requests, tampered values, stolen cookies, injection payloads) | pytest, Flask test client, sqlite3 | `tests/security/` |
| End-to-end (TC-E) | Complete user journeys in a real browser against a live server, including MFA, CSP behaviour and the phone layout | Playwright (Chromium) | `tests/e2e/` |
| Static analysis (SCAN-01) | Insecure code patterns in `app/`, `scripts/` and `wsgi.py` | Bandit | CI and `docs/reports/` |
| Dependency scan (SCAN-02) | Known vulnerabilities in pinned packages | pip-audit | CI and `docs/reports/` |
| Coverage (COV-01) | Share of application lines run by the tests; target at least 90% | pytest-cov | CI and `docs/reports/` |
| Acceptance (UAT) | Walk-through of each role's tasks against the user stories, with screenshots | Playwright screenshots, manual review | `docs/screenshots/` |

### 3.1 Test data and isolation

Every test builds a fresh application with three new SQLite databases in a temporary folder and freshly generated keys, so tests never touch the developer's data and cannot affect each other. A small synthetic data set (two students, two staff members, one administrator and two cases) is created by the `world` fixture in `tests/conftest.py`. No real personal data is used anywhere (ethical requirement ER-07).

### 3.2 Testing through the real security controls

CSRF protection stays switched on in every test. Test helpers read the CSRF token from the page, as a browser does, so every passing form test also proves that the form carries a token. Logins in tests go through the real login and MFA pages with real TOTP codes, which also respect the replay protection.

## 4. Test case catalogue

### 4.1 Unit tests

| ID | Area | What is checked | Linked requirement |
|---|---|---|---|
| TC-U-01 | Field encryption | Round trip, random IV (equal values give different tokens), Unicode, valid key generation | SR-02 |
| TC-U-02 | Field encryption | Tampered token rejected, wrong key rejected, generic error message, key rotation with MultiFernet | SR-02 |
| TC-U-03 | Password hashing | bcrypt format, unique salts, verify right and wrong, damaged hash fails closed, work factor from config | SR-01 |
| TC-U-04 | Password policy | Length 12 to 64, 72-byte limit, common passwords, no email name or student ID, not repetitive | SR-16 |
| TC-U-05 | MFA | Secret length, correct code, clock drift window, old and wrong codes, replay refused, QR image | SR-18 |
| TC-U-06 | Form validation | Student ID, names in any script, email domain, password match, privacy acknowledgement, no role field, category and status allow-lists, lengths, control characters | SR-12 |
| TC-U-07 | Workflow | Every allowed and refused status transition | SR-13 |
| TC-U-08 | Access policy | View, notes, status, note, reply, assign and archive rules per role | SR-03, SR-04, SR-05 |
| TC-U-09 | Audit chain | Valid chain, key dependence, edited and deleted entries detected, trimming, outcome check, separate database | SR-14 |
| TC-U-10 | Database | CHECK, UNIQUE and archive constraints, references, cascade delete, rollback, fixed-query filters, LIKE escaping | SR-11, SR-15 |
| TC-U-11 | Configuration | Missing or weak secrets stop start-up, invalid keys, production refuses debug and demo tools, secure default environment | SR-08 |
| TC-U-12 | Helpers and model | Local time display, log line-break filter, session identity, secrets hidden from `repr` | SR-09, SR-19 |

### 4.2 Integration tests

| ID | Scenario | Expected result | Linked requirement |
|---|---|---|---|
| TC-I-01 | Register then log in | Account created with role student, dashboard shown | FR-01 to FR-03 |
| TC-I-02 | Database layout | Three separate files in WAL mode; no case or audit tables in users.db | SR-23 |
| TC-I-03 | Duplicate registration | Same neutral message for used email or used student ID | SR-17 |
| TC-I-04 | First staff login | Forced MFA set-up with QR image, then access | FR-04, SR-18 |
| TC-I-05 | Logout | Ends the session; only POST is accepted | FR-07, SR-19 |
| TC-I-06 | Password change | Forced change for temporary passwords, wrong current password refused, optional student MFA | FR-05, FR-06 |
| TC-I-07 | Submit request | Stored with status New, reference, encrypted text and audit entry; only own cases listed | FR-08 to FR-10 |
| TC-I-08 | Student reply | Awaiting Student moves to In Progress | FR-12, FR-13 |
| TC-I-09 | Closed case | Student cannot reply | FR-12 |
| TC-I-10 | Staff casework | Caseload, status change, message, note and history | FR-16 to FR-21 |
| TC-I-11 | Assignment | Admin assigns; only active staff; no double assignment | FR-24 |
| TC-I-12 | Archive | Only after closing; archived cases read-only | FR-25 |
| TC-I-13 | User management | Create, role change, deactivate, reactivate, unlock, reset password and MFA | FR-26, FR-27 |
| TC-I-14 | Data export | Own data only, no staff notes, no password data, no-store | FR-14, ER-05 |
| TC-I-15 | Admin oversight | Overview, filters, audit filters and verification | FR-23, FR-28, FR-30, FR-31 |
| TC-I-16 | Command-line tasks | init-db, seed-demo, totp-code, verify-audit, create-admin, generate-keys, key generation before set-up (keygen module), rotate key, purge | FR-32, ER-04 |
| TC-I-17 | Error pages | Friendly 404 and 405 pages | SR-08 |

### 4.3 Security tests (STRIDE)

| ID | STRIDE | Threat | Attack performed by the test | Expected result |
|---|---|---|---|---|
| TC-S-01 | S | T-01 | Open nine protected URLs without logging in | Redirect to login |
| TC-S-02 | S | T-01 | Five wrong passwords, then the right one | Account locked, right password refused, lock audited |
| TC-S-03 | I | T-15 | Unknown email versus wrong password | Identical responses |
| TC-S-04 | S | T-02 | Staff password without TOTP; wrong code; five wrong codes; expired MFA step | No access; lockout after five wrong codes |
| TC-S-05 | S | T-02 | Reuse a TOTP code after logout | Refused |
| TC-S-06 | S | T-03 | Inspect cookies in testing and production | HttpOnly, SameSite=Lax; Secure in production |
| TC-S-07 | S | T-03 | Copy the session cookie, log out, replay it in another client | Old cookie rejected |
| TC-S-08 | S | T-03 | Make the session idle for 21 minutes or 9 hours old | Session ended and audited |
| TC-S-09 | S | T-03 | Plant a value in the session before login | Removed at login (no fixation) |
| TC-S-10 | T | T-04 | POST without a token, with a forged token, on several forms | 400 and CSRF_REJECTED audit entry |
| TC-S-11 | T | T-05 | SQL injection payloads in login, case filters and audit search | No bypass, no error, tables intact |
| TC-S-12 | E | T-22 | Register with an extra `role=admin` field | Account is a student |
| TC-S-13 | T | T-06 | Post a status not allowed by the workflow; post a made-up staff ID | 400, nothing changed |
| TC-S-14 | T | T-07 | Edit one character of an encrypted value in the database file | Detected; generic error page |
| TC-S-15 | R | T-09 | UPDATE and DELETE on audit_log directly | Blocked by triggers |
| TC-S-16 | R | T-09 | Drop the trigger, edit an entry, run the admin integrity check | Admin warned with the entry number |
| TC-S-17 | R | T-08 | Perform key actions | Entries with actor, role, target, outcome, IP and UTC time; no secrets or case text |
| TC-S-18 | I | T-10 | Student opens and replies to another student's case; staff opens a colleague's case | 403 and ACCESS_DENIED audit entry |
| TC-S-19 | I | T-11 | Student views own case that has an internal note | No note text, panel or note event |
| TC-S-20 | I | T-12 | Read the raw database and WAL files | No plain text of titles, descriptions, messages or notes |
| TC-S-21 | I | T-13 | Store script and image payloads in a title and description | Shown escaped on student and admin pages |
| TC-S-22 | I | T-14 | Cause an internal error; check production settings | Generic page with no stack trace; debug off |
| TC-S-23 | I | T-13, T-17 | Inspect response headers and templates | Strict CSP, framing blocked, nosniff, referrer and permissions policies, no inline scripts, no-store on private pages |
| TC-S-24 | D | T-18 | Four login posts with a limit of three a minute | 429 page and RATE_LIMITED audit entry |
| TC-S-25 | D | T-19 | 70 KB body; multipart body with 200 parts | 413 |
| TC-S-26 | E | T-23 | Student and staff open other roles' pages | 403 |
| TC-S-27 | E | T-24 | Staff posts to assign and archive; opens unassigned case | 403 |
| TC-S-28 | E | T-25 | Admin changes own role or deactivates self; removing the last admin | Refused |
| TC-S-29 | E | T-26 | Deactivate or promote a user who is logged in | Old session ends at the next request |
| TC-S-30 | I | T-14 | Start production without secrets; check `.gitignore` and `.env.example` | Start-up refused; secrets ignored by git |
| TC-S-31 | I | T-16 | HTTP request and HTTPS request in production; untrusted Host header | Redirect to HTTPS; HSTS; `__Host-` cookie; 400 for unknown host |
| TC-S-32 | I | T-12 | Read users.db | Only bcrypt hashes |
| TC-S-33 | D | T-20 | Expired lock and admin unlock | Login works again |

### 4.4 End-to-end tests

| ID | Journey | Expected result |
|---|---|---|
| TC-E-01 | Student registers, logs in, submits a request, replies | Reference shown, reply visible, character counter works under the CSP |
| TC-E-02 | Admin assigns, staff asks for information, student replies, staff closes, admin archives | Each step succeeds; student never sees the note; audit entries present |
| TC-E-03 | IDOR attempt in the browser, back button after logout, CSP console check | 403 page; no private data after logout; no CSP violations |
| TC-E-04 | Phone-sized screen | Menu button works with aria-expanded, all fields labelled, skip link, no sideways scrolling |

### 4.5 Scans and acceptance checks

| ID | Check | Pass criterion |
|---|---|---|
| SCAN-01 | Bandit on `app/`, `scripts/`, `wsgi.py` | No unresolved issues (false positives documented) |
| SCAN-02 | pip-audit on `requirements.txt` and `requirements-dev.txt` | No known vulnerabilities |
| COV-01 | pytest-cov on `app/` | At least 90% line coverage (CI fails below this) |
| UAT-01 to UAT-06 | Walk-through of US-01 to US-12 as student, staff and admin, with screenshots | Every acceptance criterion visibly met |

## 5. Entry and exit criteria

- **Entry:** the feature is merged into `develop`; the application starts with the testing configuration.
- **Exit:** all automated tests pass; coverage of `app/` is at least 90%; Bandit and pip-audit report no unresolved issues; every row of the traceability matrix has at least one passing test; every defect found has been fixed and retested (regression).

## 6. Environment

| Item | Version |
|---|---|
| Operating system | Windows Server 2025 (development); Ubuntu in GitHub Actions (CI) |
| Python | 3.12.9 |
| Test tools | pytest 9.2.0, pytest-cov 7.1.0, Playwright 1.65.1 with Chromium 158, Bandit 1.9.4, pip-audit 2.10.1 |

## 7. How to run the tests

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest                                   # all 210 tests
python -m pytest tests/security -v                 # STRIDE security tests only
python -m pytest -m e2e                            # browser journeys only
python -m pytest --cov=app --cov-report=html       # coverage report in htmlcov/
python -m bandit -r app scripts wsgi.py            # static analysis
python -m pip_audit -r requirements.txt            # dependency scan
```

## 8. Risks to testing

| Risk | Response |
|---|---|
| Tests pass because they test the wrong thing | Security tests are written as attacks and assert the database state as well as the HTTP status |
| Timing-dependent TOTP tests fail near a 30-second boundary | Tests use fixed timestamps for unit tests and a helper that picks an unused time step |
| Browser tests are slow or flaky | Kept to four journeys; each uses explicit waits for URLs and elements |
| One developer tests their own code | Automated tests, static analysis and an OWASP-based self-review checklist reduce this bias |

## References

Souppaya, M., Scarfone, K. and Dodson, D. (2022) *Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities*. NIST Special Publication 800-218. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://doi.org/10.6028/NIST.SP.800-218 (Accessed: 6 December 2026).
