"""Shared pytest fixtures.

Every test gets its own Flask app with:
  * three brand-new SQLite databases in a temporary folder
  * freshly generated keys (never the developer's real .env keys)
so tests never touch real data and cannot affect each other.
"""

import secrets

import pytest
from cryptography.fernet import Fernet

from app import create_app
from app import db as app_db


def make_app(tmp_path, **overrides):
    config = {
        "SECRET_KEY": secrets.token_hex(32),
        "FIELD_ENCRYPTION_KEYS": [Fernet.generate_key().decode()],
        "AUDIT_HMAC_KEY": secrets.token_hex(32),
        "DATA_DIR": str(tmp_path / "data"),
        "LOG_DIR": str(tmp_path / "logs"),
    }
    config.update(overrides)
    application = create_app("testing", config)
    app_db.init_schema(application)
    return application


@pytest.fixture
def app(tmp_path):
    return make_app(tmp_path)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def app_ctx(app):
    """An application context for unit tests that call services directly."""
    with app.app_context():
        yield app
