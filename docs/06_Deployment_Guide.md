# Deployment Guide

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stage | Deployment |
| Document ID | SSCMS-DOC-06 |
| Version | 1.0 |

This guide explains how to install and run the system safely: first on a developer or marker's computer, then in production behind HTTPS, and optionally in a container. It follows the secure deployment practices taught in Week 2 (hardened configuration, secrets management, monitoring) and the "secure by default" practice PW.9 of the NIST SSDF (Souppaya, Scarfone and Dodson, 2022, p. 16).

## 1. Requirements

- Python 3.12 (tested with 3.12.9) on Windows or Linux
- About 200 MB of disk space for the virtual environment
- For production: a reverse proxy that terminates TLS (Nginx, IIS or a load balancer) and a valid TLS certificate

## 2. Local installation (development or review)

```bash
# 1. Get the code and create an isolated virtual environment
git clone <repository-url> secure-student-support-system
cd secure-student-support-system
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate      # Linux or macOS

# 2. Install the pinned dependencies
pip install -r requirements.txt   # add requirements-dev.txt to run the tests

# 3. Create the .env file from the example and generate fresh secrets
copy .env.example .env            # Windows  (cp .env.example .env on Linux)
flask --app wsgi generate-keys    # prints SECRET_KEY, FIELD_ENCRYPTION_KEYS, AUDIT_HMAC_KEY
```

Paste the three printed lines into `.env` (replacing the empty values) and keep `APP_ENV=development` for a local run. The application refuses to start if any secret is missing or too short.

```bash
# 4. Create the three databases and load the synthetic demo data
flask --app wsgi init-db
flask --app wsgi seed-demo        # prints the demo accounts and MFA secrets

# 5. Start the development server
flask --app wsgi run --port 5000
```

Open http://127.0.0.1:5000. The demo accounts are listed in the README. Staff and admin accounts need a one-time code: either add the printed MFA secret to an authenticator app, or run `flask --app wsgi totp-code <email>` in a second terminal. A code can be used only once, so wait for the next one if it is refused.

To start again with fresh demo data, stop the server, delete the `instance` folder, and repeat step 4.

## 3. Production deployment

### 3.1 Server preparation

1. Create a dedicated service account (for example `sscms`) with no login shell and no administrator rights.
2. Install the code in a folder owned by root or an administrator, readable by the service account.
3. Create a data folder outside the web root for the databases and logs, owned only by the service account:
   - Linux: `mkdir -p /var/lib/sscms/logs && chown -R sscms:sscms /var/lib/sscms && chmod 700 /var/lib/sscms` (the app also sets each database file to mode 600).
   - Windows: give the service account Modify rights on the data folder and remove inherited access for other users.
4. Keep the operating system and Python patched, and allow only ports 80 and 443 through the firewall.

### 3.2 Secrets and configuration

Set these as real environment variables of the service (or in a secrets manager such as HashiCorp Vault or Azure Key Vault). Do not copy the development `.env` file to the server.

| Variable | Value in production |
|---|---|
| `APP_ENV` | `production` |
| `SECRET_KEY` | 48 or more random characters from `generate-keys` |
| `FIELD_ENCRYPTION_KEYS` | One Fernet key (add a second one only during key rotation) |
| `AUDIT_HMAC_KEY` | 48 or more random characters, different from `SECRET_KEY` |
| `DATA_DIR`, `LOG_DIR` | The protected data folder from 3.1 |
| `TRUSTED_HOSTS` | The public host name, for example `support.example.ac.uk` |
| `STUDENT_EMAIL_DOMAIN` | The university's student email domain |
| `RATELIMIT_STORAGE_URI` | `memory://` for one server; `redis://...` when there are several |
| `TRUSTED_PROXY_COUNT` | `0` when using waitress (see 3.3) |
| `DEMO_TOOLS_ENABLED` | `false` (the production configuration refuses `true`) |

The production configuration also refuses to start if `DEBUG` is on or the HTTPS settings are off, so a misconfigured server fails closed instead of running insecurely.

Keep a copy of the encryption key and the audit key in a separate, access-controlled store (for example a key vault or a sealed offline copy held by IT Security). If the encryption key is lost, the encrypted case text cannot be recovered; if it is stored next to the database, encryption gives no protection (ICO, n.d.b).

### 3.3 Application server (waitress)

```bash
flask --app wsgi init-db
flask --app wsgi create-admin --email it.admin@example.ac.uk --name "IT Administrator"
waitress-serve --listen=127.0.0.1:8000 --ident=sscms \
  --trusted-proxy=127.0.0.1 \
  --trusted-proxy-headers="x-forwarded-for x-forwarded-proto x-forwarded-host" \
  wsgi:app
```

- `--listen=127.0.0.1:8000` makes the application reachable only from the same machine, so all traffic must pass through the TLS proxy.
- `--ident=sscms` hides the server software and version in the `Server` header.
- **Important (found while testing this guide):** waitress removes `X-Forwarded-*` headers that come from a proxy it has not been told to trust. Without the `--trusted-proxy` options the application cannot see that the original request used HTTPS, and every request is redirected to HTTPS again. With the options above, waitress accepts the headers only from the local proxy, which was verified: the login page returned 200 with `Strict-Transport-Security: max-age=31536000` and the cookie `__Host-sscms_session=...; Secure; HttpOnly; Path=/; SameSite=Lax`, while a direct HTTP request was redirected to HTTPS.

Run waitress as a service so it restarts automatically (a systemd unit on Linux, or a Windows service through a tool such as NSSM), under the `sscms` account.

### 3.4 Reverse proxy with TLS

An example Nginx configuration is in `deploy/nginx-sscms.conf`. It:

- redirects HTTP to HTTPS and allows only TLS 1.2 and 1.3 (ICO, n.d.b);
- hides the Nginx version (`server_tokens off`);
- limits request bodies to 64 KB, matching the application;
- forwards the original client address, scheme and host to waitress.

The application itself adds HSTS, the Content Security Policy and the other security headers through Flask-Talisman, so they are present whatever proxy is used.

### 3.5 Backups and restore

- Back up the three database files and the key store separately, at least daily, to encrypted, access-controlled storage. Use SQLite's online backup (`sqlite3 users.db ".backup /backup/users-<date>.db"`), which is safe while the app is running.
- Keep the audit database backups for the same period as the case records, so investigations remain possible.
- Test a restore at least once a term on a separate machine: restore the files, set the same keys, run `flask --app wsgi verify-audit` and open a few cases.

### 3.6 Routine operations

| Task | Command or action | When |
|---|---|---|
| Check audit integrity | `flask --app wsgi verify-audit` (or "Verify integrity" in the admin area) | Weekly, and before any investigation |
| Delete expired archived cases | `flask --app wsgi purge-archived --dry-run`, then without `--dry-run` | Monthly |
| Rotate the encryption key | Put a new key first in `FIELD_ENCRYPTION_KEYS` (keep the old one second), restart, run `flask --app wsgi rotate-encryption-key`, remove the old key, restart | Yearly, or at once if a key may be exposed |
| Update dependencies | Update pinned versions, run the test suite, `bandit` and `pip-audit`, then deploy | Monthly and after security advisories |
| Review logs | Check `LOG_DIR/app.log` and the audit log for repeated `ACCOUNT_LOCKED`, `ACCESS_DENIED`, `CSRF_REJECTED` and `RATE_LIMITED` events | Weekly (ideally forwarded to a SIEM) |
| Review accounts | Deactivate staff who have left; check administrator list | Each term |

## 4. Optional container deployment

A `Dockerfile` is included. It builds a small image from `python:3.12-slim`, installs only the pinned runtime dependencies, runs as a non-root user (uid 10001) and keeps the databases in a `/data` volume. Secrets are passed at run time and never baked into the image (`.dockerignore` excludes `.env`, databases, tests and documentation).

```bash
docker build -t sscms:1.0.0 .
docker run -d --name sscms --restart unless-stopped \
  --env-file /etc/sscms/production.env \
  -v sscms-data:/data \
  --network internal-proxy-net \
  sscms:1.0.0
docker exec sscms flask --app wsgi init-db
```

Do not publish port 8000 to the internet: only the reverse proxy container or host should reach it, because the container trusts proxy headers from its network. Docker was not available on the machine used for development, so the image was not built there; the same commands and settings were verified by running waitress directly (section 3.3).

## 5. Post-deployment checklist

- [ ] `https://` loads the home page; `http://` redirects to HTTPS.
- [ ] Response headers include `Strict-Transport-Security`, `Content-Security-Policy`, `X-Frame-Options: DENY` and `X-Content-Type-Options: nosniff`.
- [ ] The session cookie is named `__Host-sscms_session` and has `Secure`, `HttpOnly` and `SameSite=Lax`.
- [ ] A request with a different `Host` header gets 400.
- [ ] No demo accounts exist (`seed-demo` refuses to run in production).
- [ ] The first administrator has set up MFA.
- [ ] `flask --app wsgi verify-audit` reports the log as intact.
- [ ] Error pages show no technical details.
- [ ] Backups run and a restore has been tested.

## References

Information Commissioner's Office (ICO) (n.d.b) *Encryption*. Available at: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/security/a-guide-to-data-security/encryption/ (Accessed: 6 December 2026).

Souppaya, M., Scarfone, K. and Dodson, D. (2022) *Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities*. NIST Special Publication 800-218. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://doi.org/10.6028/NIST.SP.800-218 (Accessed: 6 December 2026).
