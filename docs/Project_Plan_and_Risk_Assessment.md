# Project Plan and Risk Assessment

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stage | Planning |
| Document ID | SSCMS-DOC-02 |
| Version | 1.0 |

## 1. Objectives

1. Replace the email and spreadsheet process of the Student Support Service with one secure web application.
2. Protect special category data with layered controls (authentication, authorisation, encryption, auditing).
3. Follow every SSDLC stage and produce the seven products listed in the scenario.
4. Show traceability from the scenario to the tests, so every control can be justified.
5. Keep the code modular and well commented so that it can be maintained and explained in the demonstration.

## 2. Development approach

The project follows an iterative SSDLC. Security activities are placed at every stage ("shift left", Week 2):

| SSDLC stage | Security activity in this project |
|---|---|
| Requirements | Data classification, security requirements, preliminary STRIDE threats, traceability matrix |
| Planning | Risk register with likelihood and impact, choice of vetted libraries |
| Design | Architecture with trust boundaries, DFD, STRIDE per element, secure design principles (least privilege, defence in depth, fail securely, complete mediation) |
| Implementation | Secure coding standards (OWASP, PEP 8), parameterised queries, encryption, code comments, small feature branches |
| Testing | Unit, integration, STRIDE-based security tests, end-to-end tests, Bandit (SAST), pip-audit (dependency scanning), coverage report |
| Deployment | Hardened configuration, secrets in environment variables, HTTPS, container image running as a non-root user |
| Evaluation and maintenance | Residual risk review, trade-off analysis, patching and monitoring plan |

Work is split into iterations. Each iteration ends with working, tested code merged from a `feature/...` branch into `develop` with a merge commit. `develop` is merged into `main` and tagged at the release point.

## 3. Milestones

The timeline is relative to the start of the development window. "Exit criteria" is the definition of done for each milestone.

| ID | Milestone | Main deliverables | Planned timing | Exit criteria | Issues |
|---|---|---|---|---|---|
| M1 | Requirements complete | Requirements Specification | Week 1 | All scenario attributes classified; BR, FR, SR and ER lists; traceability matrix drafted | #1 |
| M2 | Plan approved | This document | Week 1 | Milestones, resources, risk register agreed | #2 |
| M3 | Design complete | Design Document and diagrams | Week 1 to 2 | Architecture, use case, ER, DFD with trust boundaries, workflow, STRIDE table | #3 |
| M4 | Secure foundation | App factory, configuration, three databases, encryption and hashing modules | Week 2 | Unit tests pass for crypto, hashing and query modules | #4, #5, #6 |
| M5 | Authentication | Registration, login, lockout, sessions, MFA | Week 2 to 3 | Security tests for spoofing threats pass | #7, #8 |
| M6 | Core case management | Student, staff and admin features, audit log | Week 3 to 4 | All FRs working; integration tests pass | #9, #10, #11, #12 |
| M7 | Hardening and UI | Security headers, CSP, rate limits, error pages, polished interface | Week 4 | Header tests pass; accessibility checks done | #13, #14 |
| M8 | Test and scan | Full test suite, coverage, Bandit, pip-audit, Test Report | Week 4 to 5 | All tests pass; no unresolved high findings | #15 to #18 |
| M9 | Deployment and evaluation | Deployment Guide, Dockerfile, Evaluation Report, ethics, AI statement | Week 5 | Clean install from README works | #19, #20 |
| M10 | Release | Tagged release on `main` with release notes | Week 5 to 6 | All tests and scans pass, documents complete | #21 |

## 4. Resources

### 4.1 People

The project is carried out by one developer (the author), who acts as analyst, designer, developer, tester and documenter. Because there is no second person for code review, the following compensating controls are used: automated static analysis (Bandit), dependency scanning (pip-audit), a self-review checklist based on the OWASP secure coding practices, and a high level of automated test coverage.

### 4.2 Hardware and software

| Resource | Use |
|---|---|
| Windows workstation with Python 3.12 | Development and testing |
| Git and GitHub | Version control, branching, issue tracking, remote backup |
| Visual Studio Code | Editor |
| draw.io (diagrams.net) | Architecture, UML, ER, DFD and workflow diagrams |
| DB Browser for SQLite | Inspecting the databases (taught in Week 6) |
| Chromium (via Playwright) | End-to-end tests and screenshots |

### 4.3 Libraries and why they were chosen

The module teaches Flask, `sqlite3` with parameterised queries, `bcrypt`, the `cryptography` library (Fernet), `python-dotenv` and the Python `logging` module, so these are used first. Well-known Flask security extensions are added where they give a vetted solution instead of hand-written code (OWASP principle "economy of mechanism" and NIST SSDF practice of reusing well-secured software).

| Library | Purpose | Reason |
|---|---|---|
| Flask 3.1 | Web framework | Taught in the module; small and transparent |
| sqlite3 (standard library) | Database access | Taught in Week 6; parameterised `?` placeholders |
| bcrypt | Password hashing | Taught in Weeks 5 and 8; adaptive, salted hashing |
| cryptography (Fernet, MultiFernet) | Field encryption | Taught in Week 5; authenticated encryption, key rotation |
| python-dotenv | Secrets from `.env` | Taught in Week 5 |
| Flask-Login | Session-based authentication | Mature authentication framework; session protection |
| Flask-WTF / WTForms | Forms, validation, CSRF | CSRF tokens on every form and server-side validation |
| Flask-Limiter | Rate limiting | Brute force and flooding protection |
| Flask-Talisman | Security headers, CSP, HTTPS | Sets a consistent header policy for every response |
| PyOTP, qrcode | TOTP MFA | Standard RFC 6238 one-time passwords |
| pytest, pytest-cov, Playwright | Testing | Unit, integration, coverage and end-to-end tests |
| Bandit, pip-audit | Security scanning | SAST and dependency scanning (Week 5) |
| waitress | Production WSGI server | Works on Windows and Linux |

## 5. Project risk assessment

Project risks threaten delivery rather than the system itself.

| ID | Risk | Likelihood | Impact | Level | Response |
|---|---|---|---|---|---|
| P-01 | Scope grows beyond the time available | Medium | High | Mitigate | Fixed scope in the Requirements Specification; extras recorded as future work |
| P-02 | Loss of work (disk failure, accidental deletion) | Low | High | Mitigate | Frequent commits; push to GitHub; zip backups |
| P-03 | A library change breaks the build | Medium | Medium | Mitigate | Pinned versions in `requirements.txt`; tests run before each merge |
| P-04 | Security flaw found late | Medium | High | Mitigate | Security tests written alongside features; Bandit and pip-audit before release |
| P-05 | Single developer misses own mistakes | Medium | Medium | Mitigate | Automated tests, static analysis, OWASP self-review checklist |
| P-06 | Real personal data used by mistake | Low | High | Mitigate | Only synthetic seed data; `.gitignore` excludes databases |
| P-07 | Secrets committed to the repository | Low | High | Mitigate | `.env` ignored from the first commit; `.env.example` only; Bandit checks for hard-coded secrets |

## 6. Preliminary security risk assessment

The risk matrix taught in Week 3 is used: likelihood and impact are rated Low, Medium or High, and the combination gives Monitor, Mitigate or Urgent Fix.

| Impact \ Likelihood | Low | Medium | High |
|---|---|---|---|
| Low | Monitor | Monitor | Mitigate |
| Medium | Monitor | Mitigate | Mitigate |
| High | Mitigate | Mitigate | Urgent Fix |

Each threat from the Requirements Specification is rated before controls are applied (inherent risk). The Evaluation Report rates the same risks again after the controls (residual risk).

| Risk ID | Threat (STRIDE) | Asset | Likelihood | Impact | Inherent level | Planned mitigation |
|---|---|---|---|---|---|---|
| R-01 | T-01 Password guessing (S) | Student and staff accounts | High | High | Urgent Fix | bcrypt, password policy, lockout, rate limiting |
| R-02 | T-02 Stolen staff or admin password (S) | All case data | Medium | High | Mitigate | TOTP MFA for staff and admins |
| R-03 | T-03 Session hijacking (S) | Active sessions | Medium | High | Mitigate | Secure cookie flags, timeouts, server-side logout |
| R-04 | T-04 CSRF (T) | Case status, roles | Medium | High | Mitigate | CSRF tokens, SameSite cookies |
| R-05 | T-05 SQL injection (T, I) | All databases | High | High | Urgent Fix | Parameterised queries, validation |
| R-06 | T-06 Parameter tampering (T) | Case workflow, roles | Medium | Medium | Mitigate | Server-side allow-lists, workflow rules |
| R-07 | T-07 Database file edited (T) | Case data | Low | High | Mitigate | Authenticated encryption, file permissions |
| R-08 | T-08, T-09 Repudiation and log tampering (R) | Audit trail | Medium | High | Mitigate | Append-only, HMAC-chained audit log |
| R-09 | T-10 IDOR (I) | Other students' cases | High | High | Urgent Fix | Object-level authorisation on every request |
| R-10 | T-11 Staff notes shown to students (I) | Internal notes | Medium | High | Mitigate | Separate table and queries |
| R-11 | T-12 Database or backup theft (I) | Special category data | Medium | High | Mitigate | Field encryption, keys outside the database |
| R-12 | T-13 Cross-site scripting (I) | Sessions, data | Medium | High | Mitigate | Auto-escaping, CSP |
| R-13 | T-14 Information leakage via errors or repository (I) | Secrets, internals | Medium | Medium | Mitigate | Custom error pages, secrets in environment |
| R-14 | T-15 Account enumeration (I) | User list | Medium | Low | Monitor | Generic messages, rate limits |
| R-15 | T-16, T-17 Interception and clickjacking (I) | Traffic, user actions | Medium | High | Mitigate | HTTPS, HSTS, frame-ancestors |
| R-16 | T-18, T-19 Flooding and large requests (D) | Availability | Medium | Medium | Mitigate | Rate limits, request size limits |
| R-17 | T-20 Lockout abuse (D) | Victim's access | Medium | Low | Monitor | Time-limited lockout, admin unlock |
| R-18 | T-21 Data loss (D) | All data | Low | High | Mitigate | Transactions, WAL, backups |
| R-19 | T-22 to T-26 Elevation of privilege (E) | Admin functions, all cases | Medium | High | Mitigate | RBAC on every route, session rotation, self-protection rules |
| R-20 | T-27 Vulnerable dependency (T, E) | Whole application | Medium | High | Mitigate | Pinned versions, pip-audit, Bandit in CI |

Risks rated Urgent Fix (R-01, R-05, R-09) are addressed first in the implementation order (authentication, data access layer and access control) and each has dedicated security tests.

## 7. Quality plan

- **Definition of done** for a feature: code reviewed against the self-review checklist, comments explain why, unit and integration tests written and passing, security tests for related threats passing, documentation updated, merged with a descriptive commit.
- **Self-review checklist** (based on OWASP secure coding practices): input validated on the server; output encoded; parameterised queries only; access check on the object as well as the role; CSRF protected; no secrets or personal data in logs; errors handled safely; audit event recorded.
- **Coding standard**: PEP 8, type hints where they help, one responsibility per module.
- **Version control**: branching strategy described in the README; commit messages use a type prefix (`feat`, `fix`, `docs`, `test`, `chore`, `refactor`, `security`) and the issue number.

## 8. Communication and reporting

Progress is tracked through the GitHub issues (#1 to #21) and the merge commits on `develop`.
