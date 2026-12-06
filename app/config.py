# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Configuration classes for development, testing and production.

All secrets come from environment variables (or a local .env file loaded by
python-dotenv). Nothing secret is written in this file. If a required secret
is missing, the app refuses to start instead of running with a weak default.
This is the "fail securely" and "secure defaults" principle from Week 4.
"""

import base64
import binascii
import os
from datetime import timedelta

from dotenv import load_dotenv

# Load values from .env into os.environ. Real environment variables win,
# so a production server can set them without any .env file at all.
load_dotenv()


def _env_bool(name: str, default: bool) -> bool:
    """Read a true/false setting from the environment."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    """Read a whole number setting, falling back to the default if it is not valid."""
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_list(name: str) -> list[str]:
    """Read a comma separated list, ignoring empty items and extra spaces."""
    raw = os.environ.get(name, "")
    return [item.strip() for item in raw.split(",") if item.strip()]


def _is_valid_fernet_key(key: str) -> bool:
    """A Fernet key is 32 random bytes written in URL-safe base64 (44 characters)."""
    try:
        return len(base64.urlsafe_b64decode(key.encode("ascii"))) == 32
    except (binascii.Error, ValueError, UnicodeEncodeError):
        return False


class BaseConfig:
    """Settings shared by every environment. Safe values are the default."""

    APP_NAME = "Student Support Case Management System"
    SERVICE_NAME = "Student Support Service"

    # --- Secrets (never hard-coded) -------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY")
    FIELD_ENCRYPTION_KEYS = _env_list("FIELD_ENCRYPTION_KEYS")
    AUDIT_HMAC_KEY = os.environ.get("AUDIT_HMAC_KEY")

    # --- Databases: three separate SQLite files ---------------------------
    # Keeping accounts, case data and the audit log apart means one fault or
    # injection bug cannot expose everything (data segregation, Week 8).
    DATA_DIR = os.environ.get("DATA_DIR")  # None means "use the instance folder"
    USERS_DB_NAME = "users.db"
    CASES_DB_NAME = "cases.db"
    AUDIT_DB_NAME = "audit.db"

    # --- Session cookie settings ------------------------------------------
    SESSION_COOKIE_NAME = "sscms_session"
    SESSION_COOKIE_HTTPONLY = True  # JavaScript cannot read the cookie (helps against XSS)
    SESSION_COOKIE_SECURE = True  # cookie only travels over HTTPS
    SESSION_COOKIE_SAMESITE = "Lax"  # not sent on cross-site POSTs (helps against CSRF)
    SESSION_IDLE_MINUTES = _env_int("SESSION_IDLE_MINUTES", 20)
    SESSION_ABSOLUTE_HOURS = _env_int("SESSION_ABSOLUTE_HOURS", 8)
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=SESSION_IDLE_MINUTES)
    SESSION_REFRESH_EACH_REQUEST = True
    # We do not offer "remember me", so the remember cookie is never set.
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = True

    # --- CSRF (Flask-WTF) -------------------------------------------------
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600  # a form token is valid for one hour

    # --- Request size limit (protects against very large posts) ------------
    MAX_CONTENT_LENGTH = 64 * 1024  # 64 KB is far more than any form needs
    MAX_FORM_PARTS = 50  # no form has more than a few fields; stops "many fields" floods

    # --- Authentication rules ------------------------------------------------
    BCRYPT_ROUNDS = 12
    PASSWORD_MIN_LENGTH = 12
    PASSWORD_MAX_LENGTH = 64
    MAX_FAILED_LOGINS = _env_int("MAX_FAILED_LOGINS", 5)
    LOCKOUT_MINUTES = _env_int("LOCKOUT_MINUTES", 15)
    MFA_REQUIRED_ROLES = ("staff", "admin")
    MFA_PENDING_SECONDS = 300  # the password step is valid for 5 minutes
    MFA_ISSUER = "SSCMS Student Support"
    STUDENT_EMAIL_DOMAIN = os.environ.get("STUDENT_EMAIL_DOMAIN", "").strip().lower()

    # --- Rate limiting (Flask-Limiter) ---------------------------------------
    RATELIMIT_ENABLED = True
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True
    LOGIN_RATE_LIMIT = "10 per minute;50 per hour"
    REGISTER_RATE_LIMIT = "5 per hour"
    MFA_RATE_LIMIT = "10 per minute"

    # --- HTTPS, proxies and host names -------------------------------------------
    FORCE_HTTPS = True
    # Only these Host header values are accepted (Flask 3.1). Empty means any,
    # which is fine on a developer machine but should be set in production.
    TRUSTED_HOSTS = _env_list("TRUSTED_HOSTS") or None
    HSTS_ENABLED = True
    TRUSTED_PROXY_COUNT = _env_int("TRUSTED_PROXY_COUNT", 0)

    # --- Data retention (UK GDPR storage limitation) ----------------------------
    RETENTION_YEARS_AFTER_ARCHIVE = 6
    PAGE_SIZE = 15
    DISPLAY_TIMEZONE = "Europe/London"

    # --- Logging ---------------------------------------------------------------
    LOG_DIR = os.environ.get("LOG_DIR", "logs")
    LOG_LEVEL = "INFO"

    DEMO_TOOLS_ENABLED = False
    DEBUG = False
    TESTING = False

    @classmethod
    def validate(cls, config) -> None:
        """Stop start-up if a secret is missing or weak.

        Error messages name the setting but never print its value, so a
        failed start does not leak anything into the console or logs.
        """
        problems = []
        if not config.get("SECRET_KEY") or len(config["SECRET_KEY"]) < 32:
            problems.append("SECRET_KEY must be set and at least 32 characters long")
        keys = config.get("FIELD_ENCRYPTION_KEYS") or []
        if not keys:
            problems.append("FIELD_ENCRYPTION_KEYS must contain at least one Fernet key")
        elif not all(_is_valid_fernet_key(k) for k in keys):
            problems.append("FIELD_ENCRYPTION_KEYS contains a value that is not a valid Fernet key")
        if not config.get("AUDIT_HMAC_KEY") or len(config["AUDIT_HMAC_KEY"]) < 32:
            problems.append("AUDIT_HMAC_KEY must be set and at least 32 characters long")
        if problems:
            raise RuntimeError("Insecure configuration: " + "; ".join(problems))


class DevelopmentConfig(BaseConfig):
    """Local development over plain HTTP on 127.0.0.1."""

    SESSION_COOKIE_SECURE = False  # no TLS on the local development server
    REMEMBER_COOKIE_SECURE = False
    FORCE_HTTPS = False
    HSTS_ENABLED = False
    DEMO_TOOLS_ENABLED = _env_bool("DEMO_TOOLS_ENABLED", True)
    # DEBUG stays False on purpose: the interactive debugger would allow code
    # execution if it was ever exposed. Errors are read from logs/app.log.


class TestingConfig(BaseConfig):
    """Automated tests. Keys are generated per test run by the test fixtures."""

    TESTING = True
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False
    FORCE_HTTPS = False
    HSTS_ENABLED = False
    BCRYPT_ROUNDS = 4  # fast hashing keeps the test suite quick; never used outside tests
    RATELIMIT_ENABLED = False  # switched on only in the rate limit tests
    DEMO_TOOLS_ENABLED = True
    LOG_LEVEL = "WARNING"


class ProductionConfig(BaseConfig):
    """Production behind a TLS reverse proxy. Every secure default stays on."""

    DEMO_TOOLS_ENABLED = False
    # The "__Host-" prefix makes browsers accept the cookie only if it is
    # Secure, has Path=/ and no Domain, so a sub-domain cannot overwrite it.
    SESSION_COOKIE_NAME = "__Host-sscms_session"

    @classmethod
    def validate(cls, config) -> None:
        super().validate(config)
        # Extra guard: these must never be relaxed in production.
        if config.get("DEBUG") or not config.get("SESSION_COOKIE_SECURE") or not config.get("FORCE_HTTPS"):
            raise RuntimeError("Insecure configuration: DEBUG must be off and HTTPS settings must be on in production")
        if config.get("DEMO_TOOLS_ENABLED"):
            raise RuntimeError("Insecure configuration: DEMO_TOOLS_ENABLED must be false in production")


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name: str | None = None):
    """Pick the configuration class. Unknown or missing names fall back to
    production, so forgetting to set APP_ENV gives the safest settings."""
    name = (name or os.environ.get("APP_ENV") or "production").strip().lower()
    return CONFIGS.get(name, ProductionConfig)
