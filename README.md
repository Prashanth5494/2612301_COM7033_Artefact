# Secure Student Support Case Management System (SSCMS)

**COM7033 Secure Software Development, Assessment 1**
**Student:** Prashanth Nenavath | **Student ID:** 2612301

A secure Flask web application for a university Student Support Service. Students submit and follow support requests (academic, financial, wellbeing, disability, accommodation and other); support staff manage the cases assigned to them; administrators oversee users, assignment, archiving and a tamper-evident audit log. It replaces an email and spreadsheet process that had security, auditing and consistency problems.

![Architecture](docs/diagrams/architecture.png)

## Contents

1. [Features by role](#features-by-role)
2. [Security features](#security-features)
3. [Quick start](#quick-start)
4. [Demo accounts](#demo-accounts)
5. [Running the tests and scans](#running-the-tests-and-scans)
6. [Project structure](#project-structure)
7. [Documentation (SSDLC)](#documentation-ssdlc)
8. [Security considerations](#security-considerations)
9. [Version control and issue tracking](#version-control-and-issue-tracking)

## Features by role

| Role | What they can do |
|---|---|
| **Student** | Register with student ID and university email; submit a request (category, title, description); see status, submission date, last update and assigned adviser; read messages and reply (a reply to "Awaiting Student" moves the case back to "In Progress"); download their own data (UK GDPR right of access); switch on two-step login |
| **Support staff** | See only the cases assigned to them, filtered by status; change status through the defined workflow (New, In Progress, Awaiting Student, Closed); send messages the student can see; write internal notes the student can never see; read the case history |
| **Administrator** | Service overview with live figures; all cases with filters and pagination; assign and reassign cases to active staff; archive closed cases; create staff and admin accounts with temporary passwords; change roles, deactivate, reactivate, unlock, reset passwords and two-step login; view, filter and verify the audit log |

Every important action (login, failed login, lockout, case created, viewed, updated, assigned, archived, role changed and more) is written to a separate, append-only audit log.

## Security features

| Control | Threat it handles (STRIDE) | Where in the code |
|---|---|---|
| bcrypt password hashing (cost 12), length and block-list policy | Spoofing: password guessing | `app/security/passwords.py` |
| Lockout after 5 failures for 15 minutes, generic error messages, rate limiting (Flask-Limiter) | Spoofing, Denial of service, account enumeration | `app/services/auth_service.py`, `app/blueprints/auth.py` |
| TOTP multi-factor authentication for staff and admins, with replay protection | Spoofing: stolen staff password | `app/security/mfa.py` |
| Session regenerated at login, 20-minute idle and 8-hour absolute timeouts, server-side logout through a rotating token, HttpOnly, Secure, SameSite and `__Host-` cookie | Spoofing: session hijacking and fixation | `app/security/sessions.py`, `app/models.py` |
| Role checks on every route (deny by default) and object-level checks on every case (IDOR protection) | Elevation of privilege, Information disclosure | `app/security/access.py`, `app/services/case_service.py` |
| CSRF tokens on every form (Flask-WTF) | Tampering | `app/extensions.py`, all forms |
| Server-side validation with allow-lists (WTForms) and Jinja2 auto-escaping | Tampering, XSS | `app/forms/` |
| Parameterised SQL only, in repositories | Tampering: SQL injection | `app/repositories/` |
| Fernet field encryption of titles, descriptions, messages, notes and MFA secrets, with key rotation | Information disclosure | `app/security/crypto.py` |
| Three separate SQLite databases (users, cases, audit) | Information disclosure, data segregation | `app/db.py`, `app/schema/` |
| HMAC-SHA256 hash-chained, append-only audit log with an integrity check | Repudiation, Tampering | `app/audit.py`, `app/schema/audit.sql` |
| Security headers and strict Content Security Policy, HTTPS and HSTS (Flask-Talisman) | Information disclosure, XSS, clickjacking | `app/extensions.py` |
| Generic error pages, debug off, fail-secure configuration, secrets in environment variables | Information disclosure | `app/errors.py`, `app/config.py` |

The full threat model, trust boundaries and the reasons for each control are in [docs/03_Design_Document.md](docs/03_Design_Document.md).

## Quick start

Requirements: Python 3.12 on Windows, Linux or macOS.

```bash
git clone <repository-url> secure-student-support-system
cd secure-student-support-system
python -m venv .venv
.venv\Scripts\activate                 # Windows  (source .venv/bin/activate on Linux or macOS)
pip install -r requirements.txt

copy .env.example .env                 # Windows  (cp .env.example .env on Linux or macOS)
python -m app.security.keygen          # prints three new secrets; copy them into .env
```

Open `.env`, paste the three generated values into `SECRET_KEY`, `FIELD_ENCRYPTION_KEYS` and `AUDIT_HMAC_KEY`, and keep `APP_ENV=development`. Then:

```bash
flask --app wsgi init-db               # creates users.db, cases.db and audit.db in instance/
flask --app wsgi seed-demo             # loads synthetic demo accounts and cases
flask --app wsgi run --port 5000
```

Open http://127.0.0.1:5000. To start again with fresh demo data, stop the server, delete the `instance` folder and run `init-db` and `seed-demo` again.

For production (HTTPS, waitress, reverse proxy, backups, key rotation) follow [docs/06_Deployment_Guide.md](docs/06_Deployment_Guide.md). A `Dockerfile` is also provided.

## Demo accounts

All demo data is synthetic. These accounts exist only after `seed-demo` and cannot be created in production.

| Role | Email | Password | Two-step login |
|---|---|---|---|
| Student | `asha.verma@student.example.ac.uk` | `StudentDemo#2026` | Off |
| Student | `rahul.mehta@student.example.ac.uk` | `StudentDemo#2026` | Off |
| Student | `emily.clarke@student.example.ac.uk` | `StudentDemo#2026` | Off |
| Support staff | `priya.nair@staff.example.ac.uk` | `StaffDemo#2026!` | On |
| Support staff | `daniel.hughes@staff.example.ac.uk` | `StaffDemo#2026!` | Set up at first login |
| Administrator | `meera.iyer@staff.example.ac.uk` | `AdminDemo#2026!` | On |

**Getting a two-step login code:** `seed-demo` prints the MFA secret for each enrolled account; add it to any authenticator app (Microsoft Authenticator, Google Authenticator), or run this in a second terminal:

```bash
flask --app wsgi totp-code meera.iyer@staff.example.ac.uk
```

Each code works only once. If a code is refused, wait for the next 30-second code. For `daniel.hughes`, log in and the set-up page shows a QR code and a key; `totp-code` also works once that page has been opened.

**Things to try:** log in as Asha and open `/student/cases/3` (Rahul's case) to see the access-denied page; enter a wrong password five times to see the lockout; as Meera, assign the new cases, check the audit log and press "Verify integrity".

## Running the tests and scans

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium   # only needed for the end-to-end tests

python -m pytest                         # all 210 tests (unit, integration, security, end-to-end)
python -m pytest tests/security -v       # STRIDE security tests only
python -m pytest -m e2e                  # browser journeys only
python -m pytest --cov=app --cov-report=html   # coverage report in htmlcov/ (96%)
python -m bandit -r app scripts wsgi.py  # static analysis
python -m pip_audit -r requirements.txt  # dependency vulnerability scan
```

The same checks run in GitHub Actions on every push (`.github/workflows/ci.yml`). Results are in [docs/05_Test_Report.md](docs/05_Test_Report.md).

## Project structure

```
app/
  __init__.py          application factory create_app()
  config.py            development, testing and production settings (fail securely)
  extensions.py        Flask-Login, Flask-WTF CSRF, Flask-Limiter, Flask-Talisman and CSP
  db.py, schema/       three SQLite databases, schema, transactions
  repositories/        all SQL (parameterised), one module per database
  services/            business rules: auth, users, cases, workflow
  security/            passwords, crypto, mfa, access control, sessions
  audit.py             tamper-evident audit log
  forms/               WTForms with server-side validation
  blueprints/          routes: main, auth, account, student, staff, admin
  templates/, static/  accessible, responsive interface (no inline JavaScript)
  cli.py               init-db, create-admin, seed-demo, verify-audit, generate-keys,
                       rotate-encryption-key, purge-archived, totp-code
tests/                 unit, integration, security (STRIDE) and e2e (Playwright) tests
docs/                  SSDLC documents, diagrams, screenshots and test reports
scripts/               screenshot capture, diagram export and test report helpers
deploy/                example Nginx TLS configuration
```

## Documentation (SSDLC)

| SSDLC stage | Document |
|---|---|
| Requirements | [01 Requirements Specification](docs/01_Requirements_Specification.md) (stakeholders, business, functional, security and ethical requirements, data classification, traceability matrix) |
| Planning | [02 Project Plan and Risk Assessment](docs/02_Project_Plan_and_Risk_Assessment.md) |
| Design | [03 Design Document](docs/03_Design_Document.md) (architecture, UML use cases, workflow, ER, DFD with trust boundaries, STRIDE) |
| Testing | [04 Test Plan](docs/04_Test_Plan.md) and [05 Test Report](docs/05_Test_Report.md) |
| Deployment | [06 Deployment Guide](docs/06_Deployment_Guide.md) |
| Evaluation | [07 Evaluation Report](docs/07_Evaluation_Report.md) and [08 Professional Practice, Ethics and Compliance](docs/08_Professional_Practice_Ethics_Compliance.md) |
| Declaration | [09 AI Use Statement](docs/09_AI_Use_Statement.md) |

## Security considerations

- **Secrets:** keys live only in `.env` (git-ignored) or real environment variables. The app refuses to start if a key is missing or weak. Never commit `.env`; use `.env.example` as the template.
- **Data:** only synthetic data is used. The `instance/` folder holding the databases is git-ignored. Real deployments must complete a DPIA and an appropriate policy document (see document 08).
- **Production:** set `APP_ENV=production`, run behind HTTPS with waitress's trusted-proxy options, set `TRUSTED_HOSTS`, keep `DEMO_TOOLS_ENABLED=false`, and back up the databases and keys separately.
- **Known limitations:** bcrypt and Fernet (AES-128-CBC) are now described as legacy options by OWASP and ASVS 5.0, students are not forced to use MFA, the block list is small, and the audit log is on the same host as the application. These residual risks and the planned improvements are explained in [docs/07_Evaluation_Report.md](docs/07_Evaluation_Report.md).

## Version control and issue tracking

- **Branches:** `main` (releases, tagged `v1.0.0`), `develop` (integration) and one `feature/<name>` branch per issue, merged with `--no-ff` so each feature stays visible in `git log --graph`.
- **Issues:** commit messages refer to the issue number (for example `[#7]`).

## AI use

AI assistance was used in this project and is declared in [docs/09_AI_Use_Statement.md](docs/09_AI_Use_Statement.md).
