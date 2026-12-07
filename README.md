# Secure Student Support Case Management System (SSCMS)

**Author:** Prashanth Nenavath | **Student ID:** 2612301
**Module:** COM7033 Secure Software Development, Assessment 1
**Repository:** https://github.com/Prashanth5494/2612301_COM7033_Artefact

A secure Flask web application for a university Student Support Service. Students submit and follow support requests (academic, financial, wellbeing, disability, accommodation and other). Support staff manage the cases assigned to them. Administrators manage users, case assignment, archiving and a tamper-evident audit log. The system replaces an email and spreadsheet process that had security, auditing and consistency problems.

![Architecture](docs/diagrams/architecture.png)

## Contents

1. [Features by role](#features-by-role)
2. [Security features](#security-features)
3. [Project structure](#project-structure)
4. [How to run the application](#how-to-run-the-application)
5. [Demo accounts](#demo-accounts)
6. [Running the tests and security scans](#running-the-tests-and-security-scans)
7. [Running in production](#running-in-production)
8. [Troubleshooting](#troubleshooting)
9. [Documentation (SSDLC)](#documentation-ssdlc)
10. [Security considerations](#security-considerations)
11. [Version control](#version-control)

## Features by role

| Role | What they can do |
|---|---|
| **Student** | Register with a student ID and university email; submit a request (category, title, description); see the status, dates and assigned adviser of their own requests only; read messages and reply (a reply to "Awaiting Student" moves the case back to "In Progress"); download their own data (UK GDPR right of access); switch on two-step login |
| **Support staff** | See only the cases assigned to them; change the status through the defined workflow (New, In Progress, Awaiting Student, Closed); send messages to the student; write internal notes that students can never see; read the case history |
| **Administrator** | Service overview with live figures; all cases with filters and pages; assign cases to active staff; archive closed cases; create staff and admin accounts; change roles, deactivate, reactivate, unlock, reset passwords and two-step login; view, filter and verify the audit log |

Every important action (login, failed login, lockout, case created, viewed, updated, assigned, archived, role changed and more) is written to a separate, append-only audit log.

## Security features

| Control | Threat it handles (STRIDE) | Where in the code |
|---|---|---|
| bcrypt password hashing (cost 12), length rules and a common-password block list | Spoofing: password guessing | `app/security/passwords.py` |
| Lockout after 5 failures for 15 minutes, the same error message for every failure, rate limiting (Flask-Limiter) | Spoofing, denial of service, account enumeration | `app/logic/auth_service.py`, `app/routes/auth.py` |
| TOTP two-step login for staff and admins, with replay protection | Spoofing: stolen staff password | `app/security/mfa.py` |
| New session at login, 20-minute idle and 8-hour absolute timeouts, server-side logout through a rotating token, HttpOnly, Secure, SameSite and `__Host-` cookie | Spoofing: session hijacking and fixation | `app/security/sessions.py`, `app/models.py` |
| Role checks on every route (deny by default) and object-level checks on every case (IDOR protection) | Elevation of privilege, information disclosure | `app/security/access.py`, `app/logic/case_service.py` |
| CSRF tokens on every form (Flask-WTF) | Tampering | `app/extensions.py`, all forms |
| Server-side validation with allow-lists (WTForms) and Jinja2 auto-escaping | Tampering, cross-site scripting | `app/forms/` |
| Parameterised SQL only, kept in query modules | Tampering: SQL injection | `app/queries/` |
| Fernet field encryption of titles, descriptions, messages, notes and MFA secrets, with key rotation | Information disclosure | `app/security/crypto.py` |
| Three separate SQLite databases (users, cases, audit) | Information disclosure, data separation | `app/db.py`, `app/sql/` |
| HMAC-SHA256 hash-chained, append-only audit log with an integrity check | Repudiation, tampering | `app/audit.py`, `app/sql/audit.sql` |
| Security headers and a strict Content Security Policy, HTTPS and HSTS (Flask-Talisman) | Information disclosure, cross-site scripting, clickjacking | `app/extensions.py` |
| Generic error pages, debug off, fail-secure configuration, secrets only in environment variables | Information disclosure | `app/errors.py`, `app/config.py` |

The full threat model, trust boundaries and the reason for each control are in [docs/Design_Document.md](docs/Design_Document.md).

## Project structure

```
secure-student-support-system/
├── app/                          the Flask application
│   ├── __init__.py               application factory create_app(): config, extensions, route modules
│   ├── config.py                 development, testing and production settings (refuses weak keys)
│   ├── extensions.py             Flask-Login, CSRF, rate limiter, Talisman headers and the CSP
│   ├── db.py                     connections to the three SQLite databases, transactions
│   ├── models.py                 User model used by Flask-Login
│   ├── audit.py                  tamper-evident audit log (HMAC hash chain, integrity check)
│   ├── errors.py                 safe error pages (400, 403, 404, 429, 500)
│   ├── cli.py                    flask commands: init-db, seed-demo, create-admin, verify-audit and more
│   ├── logging_setup.py          application log with line-break filtering
│   ├── utils.py                  time and text helpers
│   ├── routes/                   web pages and URLs, one file per area
│   │   ├── main.py               home page, privacy notice, dashboard redirect
│   │   ├── auth.py               register, login, two-step login, logout
│   │   ├── account.py            profile, change password, two-step set-up, data export
│   │   ├── student.py            student requests and replies
│   │   ├── staff.py              staff caseload, status, messages, internal notes
│   │   └── admin.py              overview, cases, assignment, archive, users, audit log
│   ├── logic/                    business rules
│   │   ├── auth_service.py       login checks, lockout, two-step login
│   │   ├── user_service.py       registration and account management
│   │   ├── case_service.py       case actions and object-level access checks
│   │   └── case_workflow.py      allowed status changes
│   ├── queries/                  all SQL, with ? parameters only
│   │   ├── users_repo.py         users.db
│   │   ├── cases_repo.py         cases.db
│   │   └── audit_repo.py         audit.db
│   ├── security/                 security building blocks
│   │   ├── passwords.py          bcrypt hashing and password policy
│   │   ├── common_passwords.txt  block list of common passwords
│   │   ├── crypto.py             Fernet field encryption and key rotation
│   │   ├── keygen.py             creates the secrets for the .env file
│   │   ├── mfa.py                TOTP codes and QR code
│   │   ├── access.py             role checks and object-level checks
│   │   └── sessions.py           session token, timeouts, no-store headers
│   ├── forms/                    WTForms classes and validators (server-side validation)
│   ├── sql/                      users.sql, cases.sql, audit.sql (tables, constraints, triggers)
│   ├── templates/                Jinja2 pages for each role, shared partials, error page
│   └── static/                   app.css, app.js (no inline scripts), logo.svg
├── tests/
│   ├── conftest.py               test app, temporary databases and helpers
│   ├── unit/                     107 tests: hashing, encryption, MFA, forms, workflow, access rules
│   ├── integration/              30 tests: every route for every role, command-line tasks
│   ├── security/                 69 tests grouped by STRIDE (spoofing, tampering, repudiation, ...)
│   └── e2e/                      4 Playwright browser journeys
├── docs/                         SSDLC documents, diagrams, screenshots and test reports
├── deploy/nginx-sscms.conf       example HTTPS reverse proxy configuration
├── .github/workflows/ci.yml      CI pipeline: tests with coverage, Bandit, pip-audit
├── Dockerfile                    optional container image (non-root user)
├── wsgi.py                       entry point for flask and waitress
├── requirements.txt              pinned runtime packages
├── requirements-dev.txt          pinned test and scan tools
├── pytest.ini                    test settings
└── .env.example                  template for the secret settings (.env is never committed)
```

When the application runs, it creates two folders that are never committed: `instance/` (the three database files) and `logs/` (the application log).

## How to run the application

You need **Python 3.12** and **Git**. The commands are the same on every system except where a table shows a difference.

**1. Get the code**

```bash
git clone https://github.com/Prashanth5494/2612301_COM7033_Artefact.git
cd 2612301_COM7033_Artefact
```

If you have the submitted zip instead, extract it and open a terminal inside the extracted folder.

**2. Create and activate a virtual environment**

| System | Commands |
|---|---|
| Windows (PowerShell) | `python -m venv .venv` then `.venv\Scripts\Activate.ps1` |
| Windows (Command Prompt) | `python -m venv .venv` then `.venv\Scripts\activate.bat` |
| macOS or Linux | `python3 -m venv .venv` then `source .venv/bin/activate` |

**3. Install the packages**

```bash
pip install -r requirements.txt
```

**4. Create the `.env` file with new secret keys**

| System | Command |
|---|---|
| Windows (PowerShell) | `Copy-Item .env.example .env` |
| Windows (Command Prompt) | `copy .env.example .env` |
| macOS or Linux | `cp .env.example .env` |

Then create three random keys:

```bash
python -m app.security.keygen
```

It prints three lines (`SECRET_KEY=...`, `FIELD_ENCRYPTION_KEYS=...`, `AUDIT_HMAC_KEY=...`). Open `.env` in any text editor and replace the three empty lines with them. Keep `APP_ENV=development` for a local run. The application refuses to start if any key is missing or too short.

**5. Create the databases and load the demo data**

```bash
flask --app wsgi init-db
flask --app wsgi seed-demo
```

`init-db` creates `users.db`, `cases.db` and `audit.db` in `instance/`. `seed-demo` adds the synthetic demo accounts and six example cases (no real people or data).

**6. Start the application**

```bash
flask --app wsgi run --port 5000
```

Open **http://127.0.0.1:5000** in a browser and log in with one of the demo accounts below. Press `Ctrl+C` in the terminal to stop the server.

**To start again with fresh demo data:** stop the server, delete the `instance` folder, then run step 5 again.

## Demo accounts

All demo data is synthetic. These accounts only exist after `seed-demo`, and demo tools are refused in production.

| Role | Email | Password | Two-step login |
|---|---|---|---|
| Student | `asha.verma@student.example.ac.uk` | `StudentDemo#2026` | Off |
| Student | `rahul.mehta@student.example.ac.uk` | `StudentDemo#2026` | Off |
| Student | `emily.clarke@student.example.ac.uk` | `StudentDemo#2026` | Off |
| Support staff | `priya.nair@staff.example.ac.uk` | `StaffDemo#2026!` | On |
| Support staff | `daniel.hughes@staff.example.ac.uk` | `StaffDemo#2026!` | Set up at first login |
| Administrator | `meera.iyer@staff.example.ac.uk` | `AdminDemo#2026!` | On |

**Two-step login code for staff and admin:** open a second terminal in the project folder (with the virtual environment active) and run, for example:

```bash
flask --app wsgi totp-code meera.iyer@staff.example.ac.uk
```

Type the six digits it prints. Each code works only once, so if a code is refused, wait for the next 30-second code. You can also add the MFA secret that `seed-demo` prints to an authenticator app. For `daniel.hughes`, the first login shows a QR code to set up an authenticator app.

**Things to try**

- Log in as Asha and open `http://127.0.0.1:5000/student/cases/3` (another student's case): the page shows **403 Access denied** and the attempt is audited.
- Enter a wrong password five times for Rahul: the account is locked for 15 minutes, even for the correct password.
- As Meera, assign a new case, archive a closed case, unlock Rahul, then open **Audit log** and press **Verify integrity**.

## Running the tests and security scans

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium        # browser for the end-to-end tests

python -m pytest                             # all 210 tests
python -m pytest tests/unit                  # unit tests only
python -m pytest tests/security -v           # STRIDE security tests only
python -m pytest tests/e2e                   # browser journeys only
python -m pytest --cov=app --cov-report=html # coverage report in htmlcov/ (96%)
python -m bandit -r app wsgi.py              # static security analysis
python -m pip_audit -r requirements.txt      # known vulnerabilities in packages
```

The tests create their own temporary databases and keys, so they do not need `.env` and never touch the demo data. GitHub Actions runs the same tests and scans on every push (`.github/workflows/ci.yml`) and fails the build if coverage drops below 90%. The latest results are in [docs/Test_Report.md](docs/Test_Report.md) and `docs/reports/`.

## Running in production

For a real deployment:

- set `APP_ENV=production`, `DEMO_TOOLS_ENABLED=false` and `TRUSTED_HOSTS` in the environment, with fresh keys from `python -m app.security.keygen`;
- run the app under its own service account, and keep the data folder (`instance/`, or `DATA_DIR`) readable and writable only by that account (on Linux the app also sets each database file to mode 600);
- run the app with waitress behind an HTTPS reverse proxy (an example Nginx file is in `deploy/`);
- store the keys separately from the database backups, and back up each database separately.

waitress must be told to trust the local proxy. Otherwise it drops the `X-Forwarded-*` headers and every request is redirected to HTTPS again:

```bash
waitress-serve --listen=127.0.0.1:8000 --ident=sscms --trusted-proxy=127.0.0.1 \
  --trusted-proxy-headers="x-forwarded-for x-forwarded-proto x-forwarded-host" wsgi:app
```

A `Dockerfile` is included; the image runs as a non-root user and reads its secrets from environment variables.

## Troubleshooting

| Problem | What to do |
|---|---|
| `RuntimeError: Insecure configuration ...` | The `.env` file is missing or a key is empty. Repeat step 4. |
| `Address already in use` | Another program uses port 5000 (on macOS, AirPlay often does). Run `flask --app wsgi run --port 5050` and open http://127.0.0.1:5050. |
| `Activate.ps1 cannot be loaded` in PowerShell | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt. |
| "The database already has users" from `seed-demo` | Demo data is loaded only once. Delete the `instance` folder and run step 5 again. |
| Two-step login code refused | The code was already used or has expired. Run `totp-code` again and use the new code. |
| "Too many requests" | The login form allows 10 attempts a minute. Wait one minute. |

## Documentation (SSDLC)

| SSDLC stage | Document |
|---|---|
| Requirements | [Requirements Specification](docs/Requirements_Specification.md): stakeholders, business, functional, security and ethical requirements, data classification, traceability matrix |
| Planning | GitHub Issues #1 to #22, one for each piece of work, each closed by the commits that delivered it |
| Design | [Design Document](docs/Design_Document.md): architecture, UML use cases, workflow, ER diagram, DFD with trust boundaries, STRIDE |
| Testing | [Test Plan](docs/Test_Plan.md) and [Test Report](docs/Test_Report.md) |
| Deployment | `Dockerfile`, `deploy/nginx-sscms.conf` and [Running in production](#running-in-production) above |
| Evaluation | [Evaluation Report](docs/Evaluation_Report.md): risks re-rated after testing, trade-offs, residual risks, maintenance plan |

The draw.io source of every diagram is in `docs/diagrams/` and can be opened at https://app.diagrams.net.

## Security considerations

- **Secrets:** keys live only in `.env` (git-ignored) or real environment variables. Never commit `.env`; `.env.example` is the template.
- **Data:** only synthetic data is used. The `instance/` folder that holds the databases is git-ignored. A real deployment needs a data protection impact assessment and an appropriate policy document (see the ethical and legal requirements in the Requirements Specification).
- **Production:** HTTPS only, demo tools off, trusted host names set, and separate backups for the databases and the keys.
- **Known limitations:** bcrypt and Fernet (AES-128-CBC) are now described as older choices by OWASP and ASVS 5.0, students are not forced to use two-step login, the password block list is small, and the audit log is on the same server as the application. These residual risks and the planned improvements are explained in [docs/Evaluation_Report.md](docs/Evaluation_Report.md).

## Version control

- **Branches:** `main` holds releases (tagged), `develop` is the integration branch, and each piece of work has its own `feature/<name>` branch. Fixes found before a release use `fix/<name>`, and release checks use `release/<version>`. Every merge uses `--no-ff`, so each feature stays visible in `git log --graph`.
- **Commits:** messages follow `type(scope): summary [#issue]`, for example `feat(auth): ...` or `fix(forms): ...`, with a detailed body.
- **Issues:** the work was planned as issues #1 to #21 on the GitHub Issues page; commit messages refer to them by number.
