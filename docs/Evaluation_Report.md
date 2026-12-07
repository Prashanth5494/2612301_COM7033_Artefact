# Evaluation Report

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stage | Evaluation and Maintenance |
| Document ID | SSCMS-DOC-05 |
| Version | 1.0 |

## 1. Purpose

This report evaluates how well the security requirements reduce the risks identified in the STRIDE model, what risk remains, which trade-offs were made between usability, performance and security, and why the main design decisions were taken. It also compares the result with current industry standards and sets out a maintenance and improvement plan. The ethical and legal requirements are set out in section 10 of the Requirements Specification.

## 2. What was delivered against the objectives

| Objective | Result |
|---|---|
| Replace email and spreadsheets with one secure system | Working Flask application for students, staff and administrators covering all 33 functional requirements |
| Protect special category data with layered controls | Authentication with lockout and MFA, role and object-level authorisation, field encryption, separate databases, tamper-evident audit log, strict headers |
| Follow every SSDLC stage | Requirements, design, test and evaluation documents; GitHub issues for planning; Dockerfile, Nginx example and production steps for deployment; diagrams and automated tests |
| Traceability from scenario to tests | Matrix in the Requirements Specification; every row has passing tests (Test Report) |
| Modular, commented, explainable code | App factory, six route modules, logic modules, query modules and security modules; 210 automated tests, 96% coverage |

## 3. Effectiveness of the controls against the risks

The table re-rates each risk from the preliminary risk register (drawn up at the planning stage) after the controls were built and tested. The same Week 3 matrix is used (likelihood x impact). "Evidence" names the tests that show the control works.

| Risk | Threat | Inherent level | Main controls in place | Evidence | Residual likelihood / impact | Residual level |
|---|---|---|---|---|---|---|
| R-01 | T-01 Password guessing | Urgent Fix | bcrypt cost 12, policy and block list, lockout after 5 failures, rate limit per address | TC-U-03, TC-U-04, TC-S-02, TC-S-24 | Low / High | Mitigate (accepted) |
| R-02 | T-02 Stolen staff or admin password | Mitigate | TOTP MFA with replay protection; wrong codes count towards lockout | TC-S-04, TC-S-05 | Low / High | Mitigate (accepted) |
| R-03 | T-03 Session hijacking | Mitigate | Session cleared at login, rotating server-side token, idle and absolute timeouts, HttpOnly, Secure, SameSite, `__Host-` prefix, no-store | TC-S-06 to TC-S-09 | Low / Medium | Monitor |
| R-04 | T-04 CSRF | Mitigate | Synchronizer tokens on every form, SameSite=Lax, POST-only logout | TC-S-10 | Low / Medium | Monitor |
| R-05 | T-05 SQL injection | Urgent Fix | Fixed SQL with bound parameters only, allow-list validation | TC-S-11, TC-U-10 | Low / High | Mitigate (accepted) |
| R-06 | T-06 Parameter tampering | Mitigate | Server-side allow-lists, workflow table checked twice, role set by server | TC-S-12, TC-S-13 | Low / Medium | Monitor |
| R-07 | T-07 Database file edited | Mitigate | Authenticated encryption detects changed values; owner-only file permissions | TC-S-14 | Low / Medium | Monitor |
| R-08 | T-08, T-09 Repudiation and log tampering | Mitigate | Audit entry for every action, HMAC chain, append-only triggers, integrity check | TC-S-15 to TC-S-17, TC-U-09 | Medium / Medium | Mitigate (see 6.4) |
| R-09 | T-10 IDOR | Urgent Fix | Object-level check on every case request, audited 403 | TC-S-18, TC-E-03 | Low / High | Mitigate (accepted) |
| R-10 | T-11 Notes shown to students | Mitigate | Separate table never read for students; event filtered from timeline | TC-S-19 | Low / High | Mitigate (accepted) |
| R-11 | T-12 Database or backup theft | Mitigate | Fernet field encryption, keys outside the database, separate databases | TC-S-20, TC-S-32 | Medium / Medium | Mitigate (see 6.2) |
| R-12 | T-13 Cross-site scripting | Mitigate | Auto-escaping, strict CSP with no inline script, HttpOnly cookies | TC-S-21, TC-S-23, TC-E-03 | Low / Medium | Monitor |
| R-13 | T-14 Information leakage | Mitigate | Generic error pages, debug off, fail-secure configuration, secrets git-ignored | TC-S-22, TC-S-30 | Low / Medium | Monitor |
| R-14 | T-15 Account enumeration | Monitor | Identical login messages, dummy hash check, rate limits | TC-S-03 | Medium / Low | Monitor |
| R-15 | T-16, T-17 Interception, clickjacking | Mitigate | HTTPS redirect, HSTS one year, frame-ancestors 'none' | TC-S-23, TC-S-31 | Low / Medium | Monitor |
| R-16 | T-18, T-19 Flooding, large requests | Mitigate | Rate limits, 64 KB body limit, 50 form parts | TC-S-24, TC-S-25 | Medium / Low | Monitor |
| R-17 | T-20 Lockout abuse | Monitor | Lock expires after 15 minutes; admin unlock | TC-S-33 | Medium / Low | Monitor |
| R-18 | T-21 Data loss | Mitigate | Transactions, constraints, WAL, documented backups and restore tests | TC-U-10, TC-I-02 | Low / High | Mitigate (process) |
| R-19 | T-22 to T-26 Privilege escalation | Mitigate | Deny-by-default role checks, admin-only actions, self-protection rules, live role reload, token rotation | TC-S-12, TC-S-26 to TC-S-29 | Low / High | Mitigate (accepted) |
| R-20 | T-27 Vulnerable dependency | Mitigate | Pinned versions, pip-audit and Bandit in CI | SCAN-01, SCAN-02 | Medium / Medium | Mitigate (ongoing) |

**Overall:** the three Urgent Fix risks (R-01, R-05, R-09) are now rated Mitigate with low likelihood, and every other risk has dropped by at least one level or is held at Monitor. No risk remains at Urgent Fix. The controls are effective because each one is tested as an attack (Test Report, section 2.3), not only as a feature.

## 4. Comparison with industry standards

### 4.1 OWASP Top 10:2025

| Category (OWASP Foundation, 2025) | How the system responds | Gaps |
|---|---|---|
| A01:2025 Broken Access Control | Deny by default on every route, object-level checks, CSRF tokens, access failures logged, as A01:2025 "How to prevent" recommends | None known |
| A02:2025 Security Misconfiguration | Strict headers, debug off, fail-secure configuration, no default accounts in production | Production TLS configuration depends on the university's proxy |
| A03:2025 Software Supply Chain Failures | Pinned versions, pip-audit, Bandit, CI pipeline | No software bill of materials (SBOM) or signed builds yet |
| A04:2025 Cryptographic Failures | Authenticated encryption at rest, keys outside the code, HSTS, no-store, salted adaptive hashing | bcrypt and AES-128-CBC are now described as legacy options (6.1, 6.2) |
| A05:2025 Injection | Parameterised queries only, allow-list validation, auto-escaping, CSP | None known |
| A06:2025 Insecure Design | Threat model, trust boundaries, workflow rules, separation of duties | Design not reviewed by a second person |
| A07:2025 Authentication Failures | Block list, generic messages, lockout, MFA for privileged users, new session at login, timeouts | Students are not required to use MFA; no breached-password check |
| A08:2025 Software or Data Integrity Failures | Authenticated encryption, HMAC audit chain, CI checks | Releases are not signed |
| A09:2025 Security Logging and Alerting Failures | All authentication and access failures logged with who, what, when and where; append-only table, as A09 recommends | No real-time alerting; logs are on the same host |
| A10:2025 Mishandling of Exceptional Conditions | Global error handler, generic pages, transactions roll back (fail closed) | None known |

### 4.2 OWASP ASVS 5.0.0 (selected requirements)

| Requirement (OWASP Foundation, 2025i) | Status | Comment |
|---|---|---|
| v5.0.0-1.2.4 Parameterised queries | Met | All SQL in query modules |
| v5.0.0-2.2.1 Positive input validation | Met | WTForms allow-lists, patterns, lengths |
| v5.0.0-3.3.1, 3.3.4 Secure and HttpOnly cookies, `__Host-` prefix | Met | Prefix used in production |
| v5.0.0-3.4.1, 3.4.3, 3.4.6 HSTS, CSP with `object-src 'none'` and `base-uri 'none'`, frame-ancestors | Met | Verified in TC-S-23 and TC-S-31 |
| v5.0.0-3.5.1 Anti-forgery tokens | Met | Flask-WTF on every form |
| v5.0.0-6.2.1 Password length at least 8 (15 recommended) | Partly met | 12 is required; 15 is recommended when a password is the only factor |
| v5.0.0-6.2.4 Common password check | Partly met | Built-in list of 122 entries rather than the top 3,000 |
| v5.0.0-6.2.12 Breached password check | Not met | Future improvement (6.1) |
| v5.0.0-6.3.3 MFA at Level 2 | Partly met | Required for staff and admins, optional for students |
| v5.0.0-7.2.4 New session token at login | Met | Session cleared and rebuilt |
| v5.0.0-7.3.1, 7.3.2 Idle and absolute timeouts | Met | 20 minutes and 8 hours, enforced on the server |
| v5.0.0-7.4.1, 7.4.2 Sessions end at logout and deactivation | Met | Token rotation (TC-S-07, TC-S-29) |
| v5.0.0-8.2.2 Data-specific access (IDOR) | Met | Object-level checks |
| v5.0.0-11.3.2, 11.3.3 Approved cipher, authenticated encryption | Partly met | Authenticated (encrypt-then-MAC), but AES-128-CBC is rated Legacy in Appendix C |
| v5.0.0-11.4.2 Password hashing function | Met | bcrypt cost 12 is "Approved" in Appendix C, although Argon2id is preferred |
| v5.0.0-16.2.1, 16.3.1 to 16.3.3 Security event logging | Met | Who, what, when, where; UTC times |
| v5.0.0-16.4.1, 16.4.2 Log injection and protection | Met | Line breaks removed; append-only; HMAC chain |
| v5.0.0-16.4.3 Logs sent to a separate system | Partly met | Separate database, but on the same host |
| v5.0.0-16.5.1 Generic error messages | Met | TC-S-22 |

The system meets ASVS Level 1 for the areas checked and most of Level 2, with the gaps listed above.

## 5. Trade-offs

### 5.1 Security and usability

| Decision | Security gain | Usability cost | Judgement |
|---|---|---|---|
| Lock the account for 15 minutes after 5 failures | Stops online guessing (T-01) | A real user who mistypes five times must wait; an attacker can lock a victim out (T-20) | NCSC suggests 5 to 10 attempts before lockout and prefers throttling (NCSC, 2018a, "Use throttling or account lockout"), while NIST SP 800-63B-4 allows up to 100 (Temoshok et al., 2025, sec. 3.2.2). Five attempts was chosen because staff accounts expose many students' records; the short, self-expiring lock and admin unlock limit the denial of service. Progressive throttling is the planned improvement. |
| One generic login message | No account enumeration (T-15) | Users are not told whether they mistyped the email or the password | Accepted; this is the OWASP recommendation (OWASP Cheat Sheet Series Team, 2026d, "Authentication Responses"). The message explains the lockout rule so honest users are not confused. |
| MFA required for staff and admins only | Protects the accounts with the widest access (T-02) | Staff need a phone app; students are not protected by a second factor by default | The student group is large and some may not have a smartphone, so making MFA compulsory could stop them asking for help. Students can switch it on. This is recorded as a partial ASVS 6.3.3 gap. |
| 20-minute idle timeout | Shared library computers do not stay logged in (T-03) | A long message typed slowly may be lost when the session ends | OWASP suggests 15 to 30 minutes for this risk level (OWASP Cheat Sheet Series Team, 2026b, "Session Expiration") and NIST allows up to 1 hour at AAL2 (Temoshok et al., 2025, sec. 2.2.3). 20 minutes balances the two; a warning before expiry is a future improvement. |
| Password of 12 to 64 characters with a block list, no symbol rules | Resists guessing without pushing users to "Password1!" patterns | Some users may find 12 characters long | Follows NCSC "three random words" advice (NCSC, 2018a, "Do not use complexity requirements"). NIST requires 15 characters when a password is the only factor (Temoshok et al., 2025, sec. 3.1.1.2), so students without MFA are below that bar (see 6.1). |
| Registration says "We could not create an account with these details" | Does not confirm which detail is already used | Slightly less helpful | A duplicate must still be refused, so some enumeration remains possible; rate limiting (5 registrations an hour per address) slows it. |
| 403 page for another user's case | Clear evidence in demonstrations and audit | Reveals that a case ID exists | IDs are sequential and not secret; the authorisation check is the control, which follows the OWASP advice that hiding IDs is not enough (OWASP Cheat Sheet Series Team, 2026e, "Ensure Lookup IDs are Not Accessible Even When Guessed or Cannot Be Tampered With"). |

### 5.2 Security and performance

The following figures were measured on the development machine (2 CPU cores, Windows Server 2025, Python 3.12.9) with a test database of 200 students and 2,000 encrypted cases:

| Measure | Result | Discussion |
|---|---|---|
| bcrypt verification, cost 10 / 12 / 14 | 65 ms / 259 ms / 1,030 ms | Cost 12 adds about a quarter of a second to each login (the full login request took 268 ms). Cost 14 would take over a second per attempt, which OWASP warns can itself help a denial of service attack (OWASP Cheat Sheet Series Team, 2026a, "Using Work Factors"). Cost 12 is a fair balance on this hardware. |
| Fernet encryption or decryption of a 760-character description | About 3 microseconds each | Field encryption has no visible cost; a 15-row list decrypts 15 titles in well under a millisecond. |
| Admin overview / case list / case page / audit page | 11.7 ms / 13.2 ms / 19.0 ms / 18.6 ms (median) | Well inside the 500 ms target (NFR-03). The case page is slower because it also writes an audit entry inside an immediate transaction. |

Other performance trade-offs:

- **Audit writes are serialised.** Each entry takes the write lock (`BEGIN IMMEDIATE`) so the hash chain cannot fork. This limits write throughput to one audit entry at a time, which is acceptable for one university service but would need a dedicated logging service at larger scale.
- **The user is reloaded from the database on every request.** This costs one indexed query per request but means role changes and deactivations take effect at once (T-26). The benefit clearly outweighs the cost.
- **SQLite allows one writer at a time.** WAL mode keeps reads fast while writing. For hundreds of simultaneous caseworkers, the query layer allows a move to PostgreSQL without changing the logic modules.

### 5.3 Security and functionality

- **Encrypted fields cannot be searched.** Administrators can filter by reference, student ID, status, category and staff, but not by words inside descriptions or notes. This protects special category data if the database is copied, but makes some searches slower for staff. A future option is a separate, access-controlled search index of non-sensitive keywords.
- **Cross-database links are enforced by the logic modules, not by SQLite.** Separating the databases limits the impact of a breach, but SQLite cannot enforce a foreign key between `cases.db` and `users.db`. The logic modules only create these links from trusted values (the logged-in student, an active staff ID checked against users.db), and accounts are deactivated rather than deleted, so links stay valid.
- **Notes and messages cannot be edited.** This keeps an honest record (accountability), but a typing mistake stays visible; staff must add a correcting note.

## 6. Residual risks and limitations

### 6.1 Authentication strength

- Students who do not switch on MFA rely on a password alone, and the 12-character minimum is below the 15 characters NIST requires for single-factor passwords (Temoshok et al., 2025, sec. 3.1.1.2).
- The block list is small (122 common passwords) and there is no check against breached passwords, which ASVS asks for at Level 2 (OWASP Foundation, 2025i, v5.0.0-6.2.12).
- TOTP is not phishing-resistant: a convincing fake login page could capture a password and a current code.

### 6.2 Cryptography choices

- bcrypt was chosen because it is the method taught in the module, and it is still "Approved" with a cost of at least 10 (OWASP Foundation, 2025i, Appendix C). The OWASP Password Storage Cheat Sheet now recommends Argon2id and suggests bcrypt only for older systems where Argon2id is not available (OWASP Cheat Sheet Series Team, 2026a, "bcrypt").
- Fernet is authenticated (encrypt-then-MAC with HMAC-SHA256, which is Approved), but its AES-128 key size and CBC mode are rated Legacy in ASVS 5.0.0 Appendix C (OWASP Foundation, 2025i).
- Names, emails, student IDs and courses are not encrypted, so a stolen `users.db` would reveal who uses the service, although not why.

### 6.3 Insider misuse

An administrator or assigned caseworker can legitimately read sensitive case data. The system cannot stop a trusted person from misusing what they are allowed to see; it can only make every view visible in the audit log and limit staff to assigned cases. Regular audit review and staff training remain essential.

### 6.4 Audit log protection

The HMAC chain detects edits and deletions in the middle of the log, but someone with full access to the server and the key could delete the newest entries or rebuild the chain. ASVS asks for logs to be sent to a logically separate system (OWASP Foundation, 2025i, v5.0.0-16.4.3); here the audit database is separate but on the same host.

### 6.5 Availability and scale

Rate limits are held in memory, so they reset on restart and are not shared between servers unless Redis is configured. SQLite suits a single server. There is no automatic failover.

### 6.6 Testing limits

There has been no independent penetration test, DAST scan or load test, and acceptance testing was done by the developer (Test Report, section 8).

## 7. Justified design decisions

| Decision | Threat analysis | Business impact |
|---|---|---|
| Three separate databases | Limits what one injection flaw or stolen file exposes (T-05, T-12) | Accounts, cases and evidence can have different backup and retention plans |
| Separate `staff_notes` table | A filter mistake cannot leak notes (T-11) | Staff can write frankly while students' trust is protected |
| Object-level checks in one service function | Complete mediation against IDOR (T-10, T-24) | One rule to test and maintain |
| Workflow table checked twice | Stops tampered status values (T-06) | Every caseworker follows the same process, fixing "inconsistent case management" |
| Rotating session token | Logout and deactivation really end sessions (T-03, T-26) | Safe use of shared computers; leavers lose access at once |
| HMAC-chained, append-only audit log | Repudiation and log tampering (T-08, T-09) | Fixes the scenario's "poor auditing"; supports UK GDPR accountability and breach records |
| Admins do not do casework | Separation of duties; one compromised account cannot both change and approve | Clear responsibilities between service management and support work |
| Module-taught methods first (sqlite3, bcrypt, Fernet, dotenv, logging) plus vetted Flask extensions | Reuse well-secured software instead of writing security code by hand (Souppaya, Scarfone and Dodson, 2022, p. 12, PW.4) | Easier to explain, review and maintain |

## 8. Recommended improvements

| Priority | Improvement | Risk addressed |
|---|---|---|
| High | Migrate password hashes to Argon2id, re-hashing each user at next login (the hash format records the algorithm) | 6.2 |
| High | Re-encrypt fields with AES-256-GCM (the `cryptography` library's `AESGCM`), using the existing key rotation command as the model | 6.2 |
| High | Check new passwords against a breached-password service using k-anonymity, and require 15 characters for accounts without MFA | 6.1 |
| High | Commission an independent penetration test and add an OWASP ZAP baseline scan to the CI pipeline | 6.6 |
| Medium | Offer phishing-resistant passkeys (WebAuthn) and university single sign-on | 6.1 |
| Medium | Ship audit entries to a separate log service or SIEM with alerting, and anchor the latest chain hash outside the server each day | 6.4 |
| Medium | Replace fixed lockout with progressive throttling; warn users a minute before session expiry | 5.1 |
| Medium | Redis for shared rate limits; PostgreSQL if concurrent use grows | 6.5 |
| Low | Read-only auditor role; email notifications that contain no case details; secure attachments with malware scanning | Functionality |
| Low | Accessibility testing with students who use assistive technology | Usability |

## 9. Maintenance plan

Maintenance follows the "Respond to Vulnerabilities" practices of the NIST SSDF (Souppaya, Scarfone and Dodson, 2022, pp. 16 to 17, RV.1 and RV.2):

- run the CI pipeline (tests, Bandit, pip-audit) on every change, and pip-audit monthly even without changes;
- record every vulnerability or defect as an issue, rate it with the risk matrix, and fix it on a `hotfix/` branch;
- verify the audit chain weekly and review security events (lockouts, access denied, CSRF rejections, rate limits);
- rotate the encryption key yearly and after any suspected exposure;
- run the retention purge monthly and test backup restores each term;
- review this evaluation and the threat model whenever a feature is added.

## 10. Reflection

The project shows that the security controls work best when they are designed together. The separate notes table, the object-level check and the audit log each protect students' privacy in a different way, and the tests prove each one as an attack. Writing the threat model before the code made the testing straightforward, because each threat already had a named mitigation and an expected result.

Testing also found real problems that would have affected people. The name validator refused names written in Devanagari, which would have stopped some students from registering at all, and the deployment check found that waitress silently dropped the proxy headers. Late in the project, a clean-copy check (a fresh clone set up only by following the README) showed that the documented key generation step could never work, because the fail-secure start-up check stopped the command line from loading; a re-run of Bandit also caught an unsafe XML parser in a report helper. These findings show the value of testing with realistic data and environments, and of repeating checks from scratch, rather than only testing on the developer's own set-up.

The main lesson is that security guidance moves quickly. Methods taught in the module (bcrypt, Fernet) are sound and were the right starting point, but current OWASP guidance already prefers Argon2id and AES-256-GCM. A responsible developer should state such gaps openly, as this report does, and plan the migration rather than claim the system is complete. The ethical side matters just as much: many users are vulnerable students, so the duty of care means stating these limits honestly and fixing the most serious ones before any real data is used.

## References

National Cyber Security Centre (NCSC) (2018a) *Password policy: updating your approach*. Available at: https://www.ncsc.gov.uk/collection/passwords/updating-your-approach (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026a) *Password Storage Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026b) *Session Management Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026d) *Authentication Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Cheat Sheet Series Team (2026e) *Authorization Cheat Sheet*. OWASP Foundation. Available at: https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html (Accessed: 6 December 2026).

OWASP Foundation (2025) *OWASP Top 10:2025*. Available at: https://top10.owasp.org/2025/ (Accessed: 6 December 2026).

OWASP Foundation (2025i) *OWASP Application Security Verification Standard 5.0.0*. Available at: https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en (Accessed: 6 December 2026).

Souppaya, M., Scarfone, K. and Dodson, D. (2022) *Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities*. NIST Special Publication 800-218. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://doi.org/10.6028/NIST.SP.800-218 (Accessed: 6 December 2026).

Temoshok, D., Fenton, J., Choong, Y.-Y., Lefkovitz, N., Regenscheid, A., Galluzzo, R. and Richer, J. (2025) *Digital Identity Guidelines: Authentication and Authenticator Management*. NIST Special Publication 800-63B-4. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://pages.nist.gov/800-63-4/sp800-63b.html (Accessed: 6 December 2026).
