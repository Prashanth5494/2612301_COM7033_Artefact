# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Create fresh secrets for the .env file.

Run it with:  python -m app.security.keygen

This is a plain module on purpose, not only a flask command. The application
refuses to start when a key is missing (see BaseConfig.validate), so on a fresh
copy the flask command line cannot load yet. This module needs no app and no
.env file, so the keys can always be created first. Nothing is stored; the
three lines are only printed for the person setting up the server.
"""

import secrets

from cryptography.fernet import Fernet


def new_env_lines() -> list[str]:
    """Three KEY=value lines with new random values from the operating system."""
    return [
        # 48 random bytes, URL-safe base64: well over the 32 characters required.
        f"SECRET_KEY={secrets.token_urlsafe(48)}",
        # A Fernet key is 32 random bytes in URL-safe base64.
        f"FIELD_ENCRYPTION_KEYS={Fernet.generate_key().decode('ascii')}",
        f"AUDIT_HMAC_KEY={secrets.token_urlsafe(48)}",
    ]


if __name__ == "__main__":
    print("\n".join(new_env_lines()))
