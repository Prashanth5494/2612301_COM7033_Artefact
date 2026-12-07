# Test Report

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stage | Testing |
| Document ID | SSCMS-DOC-04 |
| Version | 1.0 |
| Test run | 6 December 2026, Windows Server 2025, Python 3.12.9, Chromium 158 (Playwright 1.65.1) |

All results in this report come from real runs of the test suite and tools. The raw outputs are kept in `docs/reports/`: `junit.xml` (machine-readable results), `test_results.md` (every test with its ID and result), `coverage_summary.txt`, `bandit_report.txt` and `pip_audit_report.txt`.

## 1. Summary

| Measure | Result |
|---|---|
| Automated tests run | 210 |
| Passed / failed / skipped | 210 / 0 / 0 |
| Unit tests (TC-U) | 107 passed |
| Integration tests (TC-I) | 30 passed |
| STRIDE security tests (TC-S) | 69 passed |
| End-to-end browser tests (TC-E) | 4 passed |
| Line coverage of `app/` | 96% (2,030 statements, 89 not run) |
| Bandit static analysis | No issues identified (2 documented false positives suppressed) |
| pip-audit dependency scan | No known vulnerabilities in runtime or development requirements |
| Defects found during testing | 9, all fixed and retested |

![Test results](screenshots/evidence_tests.png)

*Figure 1: Test results by level and overall coverage (real command output)*

## 2. Results by test level

### 2.1 Unit tests

| ID | Expected result | Actual result | Status |
|---|---|---|---|
| TC-U-01 | Encrypted text decrypts to the original; token never contains the plain text; equal inputs give different tokens | As expected for English and Unicode text; generated keys are valid Fernet keys | Pass |
| TC-U-02 | Tampered token, wrong key and invalid input raise a generic DecryptionError; rotation keeps old data readable | DecryptionError raised with the message "Stored value could not be decrypted"; rotated token readable with the new key alone | Pass |
| TC-U-03 | Hash starts with `$2b$`, salts differ, verification correct, damaged hash returns False | As expected; work factor 12 in production config and 4 in tests | Pass |
| TC-U-04 | Short, long (over 64 characters or 72 bytes), common, email-name, student-ID and repetitive passwords rejected | Each rejected with a clear message; good passphrase accepted | Pass |
| TC-U-05 | Current code accepted, one step of drift accepted, two-minute-old, wrong, malformed and reused codes refused | As expected; QR image is a valid PNG | Pass |
| TC-U-06 | Invalid student IDs, names with symbols or markup, wrong domain, mismatched passwords, missing acknowledgement, tampered category or status refused | As expected; names in Devanagari and with accents accepted after defect DEF-01 was fixed | Pass |
| TC-U-07 | Seven allowed transitions pass, eight others raise InvalidTransition | As expected | Pass |
| TC-U-08 | Owner, assigned staff and admin rules applied per action | As expected for every role and action | Pass |
| TC-U-09 | Chain verifies; editing entry 2 or deleting an entry is detected at the right position | Edit detected at entry 2; deletion detected at the next entry (3) | Pass |
| TC-U-10 | Constraints reject bad role, duplicate email, bad status or category, archiving an open case; rollback leaves nothing | IntegrityError raised in each case; half-finished insert rolled back | Pass |
| TC-U-11 | Missing or weak secrets, invalid keys, debug or demo tools in production stop start-up | RuntimeError "Insecure configuration ..." raised; unknown environment falls back to production | Pass |
| TC-U-12 | UK time shown correctly in summer and winter; line breaks removed from logs; secrets not in `repr` | As expected | Pass |

### 2.2 Integration tests

All 30 integration tests passed. They exercise every route used by the three roles against real temporary databases with CSRF protection on. The main functional results are:

| ID | Expected result | Actual result | Status |
|---|---|---|---|
| TC-I-01 | New student can register and reach "My support requests" | Account stored with role student and student ID; dashboard shown | Pass |
| TC-I-02 | Three separate database files in WAL mode | users.db, cases.db and audit.db exist, journal mode "wal"; users.db holds no case or audit tables | Pass |
| TC-I-04 | Staff without MFA must set it up first | Redirected to set-up page; QR served as PNG with no-store; access granted only after a valid code | Pass |
| TC-I-07 | Request saved as New with a reference and encrypted text | Reference such as SR-2026-00003 shown; ciphertext in the database; CASE_CREATED audited | Pass |
| TC-I-08 | Reply moves Awaiting Student to In Progress | Status changed automatically | Pass |
| TC-I-12 | Open cases cannot be archived; archived cases are read-only | Message "Only closed cases can be archived"; after closing, archive succeeds and later notes get 403 | Pass |
| TC-I-13 | Admin can manage accounts | Create (temporary password shown once), role change, deactivate, reactivate, unlock, reset password and MFA all audited | Pass |
| TC-I-14 | Export holds only the student's own data and no notes | JSON contains the student's case only; note text and password data absent; `Cache-Control: no-store` | Pass |
| TC-I-16 | CLI tasks work | Demo data loaded once only; purge deletes a case archived 7 years ago with its notes; rotation re-encrypts all values; key generation works in an empty folder with no secrets set | Pass |

### 2.3 STRIDE security tests

| ID | STRIDE | Expected result | Actual result | Status |
|---|---|---|---|---|
| TC-S-01 | S | Protected pages redirect to login | All nine URLs returned 302 to `/auth/login` | Pass |
| TC-S-02 | S | Lockout after 5 failures | Correct password refused while locked; ACCOUNT_LOCKED and LOGIN_BLOCKED_LOCKED in the audit log | Pass |
| TC-S-03 | I | No account enumeration | Page for unknown email identical to page for wrong password (apart from the per-request CSRF token) | Pass |
| TC-S-04 | S | MFA required for staff | No access with password alone or wrong code; 5 wrong codes lock the account; MFA step expires after 5 minutes | Pass |
| TC-S-05 | S | Codes cannot be replayed | Reused code refused: "That code was not accepted" | Pass |
| TC-S-06 | S | Secure cookie flags | `HttpOnly; SameSite=Lax` in testing; `Secure` added in production | Pass |
| TC-S-07 | S | Copied cookie dead after logout | Replayed cookie redirected to login | Pass |
| TC-S-08 | S | Idle and absolute timeouts | 21 minutes idle and 9 hours old both ended the session with SESSION_EXPIRED audited | Pass |
| TC-S-09 | S | Session regenerated at login | Planted session value removed | Pass |
| TC-S-10 | T | CSRF enforced | 400 "Form expired or invalid" and CSRF_REJECTED audit entry; case status unchanged | Pass |
| TC-S-11 | T | SQL injection has no effect | Login with `' OR '1'='1` and three other payloads failed normally; filters returned 200 with no error; tables intact | Pass |
| TC-S-12 | E | Role cannot be chosen | Account registered with `role=admin` is a student | Pass |
| TC-S-13 | T | Workflow cannot be bypassed | Posting "New" for an In Progress case gave 400; made-up staff ID gave 400 | Pass |
| TC-S-14 | T | Tampered ciphertext detected | 500 generic page; no "Traceback", "DecryptionError", "InvalidToken", file paths | Pass |
| TC-S-15 | R | Audit log append-only | Both statements aborted with "audit_log is append-only" | Pass |
| TC-S-16 | R | Tampering reported | Admin saw "the audit log has been altered at entry 2" | Pass |
| TC-S-17 | R | Who, what, when, where recorded | Status change recorded with staff ID, role, case ID, outcome, 127.0.0.1 and UTC time; no password or case text in any entry | Pass |
| TC-S-18 | I | IDOR blocked | 403 for view and reply; ACCESS_DENIED audited; colleague's case 403 for staff | Pass |
| TC-S-19 | I | Notes hidden | Note text, notes panel and "Internal note added" absent from the student page | Pass |
| TC-S-20 | I | No plain text at rest | Titles, descriptions, notes and a new message absent from cases.db and its WAL file | Pass |
| TC-S-21 | I | XSS escaped | `&lt;script&gt;` in output; no executable tag on student or admin pages | Pass |
| TC-S-22 | I | No internal details | Generic error page; production `debug` is False | Pass |
| TC-S-23 | I | Headers present | CSP without `unsafe-inline`, `frame-ancestors 'none'`, `base-uri 'none'`, `X-Frame-Options: DENY`, nosniff, referrer and permissions policies, `X-Robots-Tag`; `no-store` on private pages; no inline scripts in templates | Pass |
| TC-S-24 | D | Rate limit | Fourth login in a minute returned 429 "Too many requests"; RATE_LIMITED audited | Pass |
| TC-S-25 | D | Large requests refused | 413 for 70 KB body and for 200-part multipart body | Pass |
| TC-S-26 | E | Role pages protected | 403 for every cross-role page tried | Pass |
| TC-S-27 | E | Admin actions protected | 403 for staff assign, archive and unassigned case | Pass |
| TC-S-28 | E | Admin self-protection | Own role change and self-deactivation refused; last admin protected | Pass |
| TC-S-29 | E | Old sessions end | Deactivated and promoted users redirected to login on the next request | Pass |
| TC-S-30 | I | Secrets required and ignored | Production start-up refused without secrets; `.env` and `*.db` in `.gitignore` | Pass |
| TC-S-31 | I | HTTPS enforced | HTTP redirected to HTTPS; HSTS one year; cookie `__Host-sscms_session` with Secure and Path=/; unknown Host header 400 | Pass |
| TC-S-32 | I | Hashed passwords | Only `$2b$12$...` values in users.db | Pass |
| TC-S-33 | D | Lockout is temporary | Expired lock allowed login; admin unlock restored access | Pass |

### 2.4 End-to-end tests (Playwright)

| ID | Expected result | Actual result | Status |
|---|---|---|---|
| TC-E-01 | Full student journey works in a browser | Registered, logged in, submitted, saw reference and reply; character counter worked under the CSP | Pass |
| TC-E-02 | Case moves through all roles | Assigned, In Progress, Awaiting Student, student reply (note never visible to the student), Closed, Archived; audit entries found with the audit filter | Pass |
| TC-E-03 | Security behaviour in the browser | 403 page for another student's case; back button after logout showed the login page; zero CSP violations in the console | Pass |
| TC-E-04 | Phone layout and accessibility basics | Menu toggled with `aria-expanded="true"`; every field has a label; skip link present; page width not more than 390 px | Pass |

## 3. Coverage

| Module group | Line coverage |
|---|---|
| Security modules (`app/security/`) | 93% to 100% (mfa.py and passwords.py 100%) |
| Audit, models, query modules, workflow, extensions | 99% to 100% |
| Logic modules | 88% to 95% |
| Route modules | 84% to 94% |
| Configuration, database, CLI, errors | 92% to 98% |
| **Total** | **96%** |

The lines not covered are mainly rare error branches, for example the duplicate-registration race handled by the database UNIQUE constraint, and a CLI message for an account without an MFA secret. The full per-module table is in `docs/reports/coverage_summary.txt`, and an HTML report can be produced with `python -m pytest --cov=app --cov-report=html`.

## 4. Static analysis and dependency scanning

![Scan results](screenshots/evidence_scans.png)

*Figure 2: Bandit and pip-audit results (real command output)*

| Tool | First run | Action taken | Final result |
|---|---|---|---|
| Bandit 1.9.4 | 4 low-severity findings: 2 x B105 (possible hard-coded password) in `app/audit.py`; B404 and B603 (subprocess) in `scripts/capture_screenshots.py` | B105: false positives on the event names `PASSWORD_CHANGED` and `PASSWORD_RESET`; suppressed with a targeted `# nosec B105` and an explaining comment. B404/B603: the subprocess call was removed and the code reads the value in-process | No issues identified |
| Bandit 1.9.4 (re-run before release) | 3 findings in the later report helper `scripts/test_results_table.py`: B405 and B314 (standard-library XML parsing, medium) and B105 (the dictionary key "PASS" read as a password) | XML now parsed with `defusedxml` (pinned in requirements-dev.txt); counters renamed so no suppression is needed | No issues identified |
| pip-audit 2.10.1 | No known vulnerabilities | None needed | No known vulnerabilities |

Both tools run automatically in the GitHub Actions pipeline (`.github/workflows/ci.yml`) on every push and pull request, together with the test suite, which fails if coverage drops below 90%.

## 5. Defects found and fixed

Testing found real defects, which shows that the tests check behaviour rather than simply passing. Each fix was retested with the full suite (regression testing).

| ID | Found by | Defect | Fix | Commit |
|---|---|---|---|---|
| DEF-01 | TC-U-06 | The name validator refused names written in Devanagari, because Indic vowel signs are Unicode combining marks, not letters. Real students would have been unable to register. | Validation now checks Unicode categories (letters and marks) | aaf1d2f |
| DEF-02 | Test warnings | WTForms 3.3 warned that tuple choices will stop working in 3.4 | All select fields use `SelectChoice` through one helper | aaf1d2f |
| DEF-03 | TC-E-02 | In case lists only the reference number was a link; users click the title | Titles are links in all three lists | db1db70 |
| DEF-04 | TC-S-31 | An untrusted Host header produced a 500 error instead of 400, because the error page could not build URLs | Plain-text 400 handler for `SecurityError` | 7b8eb45 |
| DEF-05 | Bandit B404/B603 | Screenshot helper started a subprocess | Subprocess removed | cb3aa57 |
| DEF-06 | Bandit B105 | False positives on event names | Documented targeted suppression | cb3aa57 |
| DEF-07 | Smoke test of the CLI | CLI commands failed outside the `flask` launcher (no application context) | `@with_appcontext` on every command | 9074023 |
| DEF-08 | Clean-copy check (fresh clone, new virtual environment, README steps) | `flask --app wsgi generate-keys` could never run on a new installation, because the app correctly refuses to start without keys | Keys are generated by `python -m app.security.keygen`, which needs no app; regression test in TC-I-16 | 9174cf3 |
| DEF-09 | Bandit re-run before release | Report helper parsed XML with the standard library (B314, B405) and had a B105 false positive | `defusedxml` and renamed counters | 454c79f |

The screenshot helper (DEF-05) and the report helper (DEF-09) were development tools outside the application. They were removed from the repository in v1.3.0, so Bandit now scans `app/` and `wsgi.py`.

## 6. User acceptance walk-through

The developer walked through each user story as each role using the running application (a small Playwright helper drove the real interface and saved the screenshots in `docs/screenshots/`). This is a developer-led acceptance check, not testing with real students and staff, which is recorded as a limitation.

| ID | User stories | Evidence | Result |
|---|---|---|---|
| UAT-01 | US-01 Register | `register.png` | Accepted |
| UAT-02 | US-02, US-03, US-04 Submit, track and reply | `student_dashboard.png`, `student_case.png`, `student_new_request.png` | Accepted |
| UAT-03 | US-05, US-06, US-07 Staff caseload, status and notes | `staff_caseload.png`, `staff_case.png` (internal notes panel clearly marked) | Accepted |
| UAT-04 | US-08, US-09 Assign and archive | `admin_cases.png`, `admin_case_assign.png` | Accepted |
| UAT-05 | US-10, US-11 Users and audit log | `admin_users.png`, `admin_user_detail.png`, `admin_audit.png`, `admin_audit_verified.png` | Accepted |
| UAT-06 | US-12 and security messages | `login_failed_generic.png`, `csrf_rejected.png`, `mfa_prompt.png`, `student_idor_denied.png`, `mobile_student_dashboard.png` | Accepted |

## 7. Evidence of data protection at rest

![Raw database rows](screenshots/evidence_raw_database.png)

*Figure 3: Raw rows read straight from the database files: case titles, descriptions, notes and MFA secrets are Fernet tokens; passwords are bcrypt hashes*

![Audit chain](screenshots/evidence_audit_chain.png)

*Figure 4: The audit chain (each entry holds the previous entry's hash), the trigger blocking an UPDATE, and the integrity check*

## 8. Limitations of the testing

- No independent penetration test or DAST scan (for example OWASP ZAP) was carried out; all security tests were written by the developer.
- No load or stress testing; behaviour under many simultaneous users (SQLite has one writer at a time) has not been measured.
- The production TLS set-up (reverse proxy certificates and ciphers) was not tested, because it depends on the university's servers.
- Acceptance testing was done by the developer, not by real students and caseworkers, so usability findings are limited.
- Coverage shows which lines ran, not that every possible input was tried; fuzz testing was not performed.

These limitations are taken forward into the Evaluation Report as residual risks and recommended next steps.

## 9. Conclusion

All 210 automated tests pass, coverage is 96%, and both security scans are clean. Every threat T-01 to T-27 and every security requirement SR-01 to SR-26 has at least one passing test or scan, so the exit criteria in the Test Plan are met.
