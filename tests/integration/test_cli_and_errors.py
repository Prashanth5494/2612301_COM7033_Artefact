# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Integration tests: command-line tasks and error pages."""

import os
import re
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

from cryptography.fernet import Fernet

from app.db import get_db, transaction
from app.repositories import cases_repo, users_repo
from app.security.crypto import FieldCipher, init_cipher
from app.services import case_service
from app.utils import now_iso, to_iso, utc_now

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_init_db_and_seed_demo(app):
    """TC-I-16: databases are created and synthetic demo data is loaded once."""
    runner = app.test_cli_runner()
    assert "Databases ready" in runner.invoke(args=["init-db"]).output
    out = runner.invoke(args=["seed-demo"]).output
    assert "Synthetic demo data loaded" in out and "MFA secret for meera.iyer" in out
    with app.app_context():
        assert users_repo.list_users(None, None, 50, 0)[1] == 6
        assert cases_repo.search_cases({"archived": True}, 10, 0)[1] == 1
    again = runner.invoke(args=["seed-demo"])
    assert again.exit_code != 0 and "already has users" in again.output


def test_demo_tools_can_be_disabled(app):
    """TC-I-16: in production the demo helpers refuse to run."""
    app.config["DEMO_TOOLS_ENABLED"] = False
    runner = app.test_cli_runner()
    assert runner.invoke(args=["seed-demo"]).exit_code != 0
    assert runner.invoke(args=["totp-code", "a@b.ac.uk"]).exit_code != 0


def test_totp_code_and_verify_audit(app):
    """TC-I-16"""
    runner = app.test_cli_runner()
    runner.invoke(args=["seed-demo"])
    code = runner.invoke(args=["totp-code", "priya.nair@staff.example.ac.uk"]).output.strip()
    assert re.fullmatch(r"\d{6}", code)
    assert "Audit log intact" in runner.invoke(args=["verify-audit"]).output


def test_create_admin_command(app):
    """TC-I-16: first administrator, with the password policy enforced."""
    runner = app.test_cli_runner()
    weak = runner.invoke(args=["create-admin", "--email", "boss@staff.example.ac.uk", "--name", "Boss"],
                         input="password1234\npassword1234\n")
    assert weak.exit_code != 0
    ok = runner.invoke(args=["create-admin", "--email", "boss@staff.example.ac.uk", "--name", "Boss Person"],
                       input="Strong-Admin-Phrase-9\nStrong-Admin-Phrase-9\n")
    assert ok.exit_code == 0
    with app.app_context():
        assert users_repo.get_by_email("boss@staff.example.ac.uk").role == "admin"


def test_generate_keys_prints_valid_values(app):
    """TC-I-16"""
    out = app.test_cli_runner().invoke(args=["generate-keys"]).output
    values = dict(line.split("=", 1) for line in out.strip().splitlines())
    assert len(values["SECRET_KEY"]) >= 32 and len(values["AUDIT_HMAC_KEY"]) >= 32
    Fernet(values["FIELD_ENCRYPTION_KEYS"].encode())


def test_keygen_module_works_on_a_fresh_copy_without_any_keys(tmp_path):
    """TC-I-16 (DEF-08): the README set-up step must work before .env has keys.

    The app refuses to start without keys, so key generation cannot depend on
    the flask command line. Run the module exactly as the README says, with all
    secrets removed from the environment and an empty working directory.
    """
    env = {k: v for k, v in os.environ.items()
           if k not in ("SECRET_KEY", "FIELD_ENCRYPTION_KEYS", "AUDIT_HMAC_KEY", "APP_ENV")}
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    result = subprocess.run([sys.executable, "-m", "app.security.keygen"], cwd=tmp_path, env=env,
                            capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == 0, result.stderr
    values = dict(line.split("=", 1) for line in result.stdout.strip().splitlines())
    assert set(values) == {"SECRET_KEY", "FIELD_ENCRYPTION_KEYS", "AUDIT_HMAC_KEY"}
    assert len(values["SECRET_KEY"]) >= 32 and len(values["AUDIT_HMAC_KEY"]) >= 32
    Fernet(values["FIELD_ENCRYPTION_KEYS"].encode())


def test_rotate_encryption_key(app, world):
    """TC-I-16: after rotation all data is readable with the new key alone."""
    old_keys = app.config["FIELD_ENCRYPTION_KEYS"]
    new_key = Fernet.generate_key().decode()
    app.config["FIELD_ENCRYPTION_KEYS"] = [new_key] + old_keys
    init_cipher(app)
    out = app.test_cli_runner().invoke(args=["rotate-encryption-key"]).output
    assert "re-encrypted" in out
    only_new = FieldCipher([new_key])
    with app.app_context():
        row = cases_repo.get_case(world.case_a)
        assert only_new.decrypt(row["description_enc"]).startswith("I am finding it hard")


def test_purge_archived_after_retention_period(app, world):
    """TC-I-16 / ER-04: storage limitation."""
    with app.app_context():
        old = to_iso(utc_now() - timedelta(days=365 * 7))
        with transaction("cases"):
            cases_repo.set_status(world.case_a, "Closed", now_iso())
            cases_repo.set_archived(world.case_a, world.admin.id, old)
    runner = app.test_cli_runner()
    assert "1 archived case(s)" in runner.invoke(args=["purge-archived", "--dry-run"]).output
    assert "deleted" in runner.invoke(args=["purge-archived"]).output
    with app.app_context():
        assert cases_repo.get_case(world.case_a) is None
        assert get_db("cases").execute("SELECT COUNT(*) FROM staff_notes").fetchone()[0] == 0
        assert case_service.purge_expired(6) == []


def test_error_pages(client):
    """TC-I-17: friendly 404 and 405 pages."""
    missing = client.get("/no-such-page")
    assert missing.status_code == 404 and "Page not found" in missing.get_data(as_text=True)
    assert client.get("/auth/logout").status_code in (302, 405)
    assert client.delete("/").status_code == 405
