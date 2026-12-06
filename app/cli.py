# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Command-line tasks for administrators (run with: flask --app wsgi <command>).

These tasks need access to the server and its environment variables, so they
are only available to the people who run the service, not to web users.
Flask runs each command inside an application context, so the repositories
work as usual and audit entries are recorded with the IP address "cli".
"""

import click
from flask import current_app
from flask.cli import with_appcontext

from . import db
from .audit import verify_chain
from .db import transaction
from .repositories import users_repo
from .security import mfa
from .security.crypto import decrypt_text, encrypt_text
from .security.keygen import new_env_lines
from .security.passwords import check_password_policy, hash_password
from .services import case_service
from .utils import now_iso


def register_cli(app) -> None:
    for command in (init_db, create_admin, seed_demo, verify_audit, generate_keys,
                    rotate_encryption_key, purge_archived, totp_code):
        app.cli.add_command(command)


@click.command("init-db")
@with_appcontext
def init_db():
    """Create the three databases (safe to run again)."""
    db.init_schema(current_app)
    click.echo("Databases ready: users.db, cases.db, audit.db")


@click.command("create-admin")
@with_appcontext
@click.option("--email", prompt=True)
@click.option("--name", prompt="Full name")
@click.password_option(prompt="Password (12 to 64 characters)")
def create_admin(email, name, password):
    """Create the first administrator account."""
    email = email.strip().lower()
    problems = check_password_policy(password, email=email)
    if problems:
        raise click.ClickException(" ".join(problems))
    if users_repo.email_exists(email):
        raise click.ClickException("An account with this email already exists.")
    with transaction("users"):
        users_repo.insert_user(email, name.strip(), hash_password(password), "admin", False, now_iso())
    click.echo(f"Administrator {email} created. Two-step login will be set up at the first login.")


# ---------------------------------------------------------------- demo data

DEMO_PASSWORDS = {
    "student": "StudentDemo#2026",
    "staff": "StaffDemo#2026!",
    "admin": "AdminDemo#2026!",
}

DEMO_STAFF = [
    # (name, email, role, pre-enrol MFA?)
    ("Meera Iyer", "meera.iyer@staff.example.ac.uk", "admin", True),
    ("Priya Nair", "priya.nair@staff.example.ac.uk", "staff", True),
    ("Daniel Hughes", "daniel.hughes@staff.example.ac.uk", "staff", False),
]

DEMO_STUDENTS = [
    ("Asha Verma", "asha.verma@student.example.ac.uk", "2400101", "MSc Data Science"),
    ("Rahul Mehta", "rahul.mehta@student.example.ac.uk", "2400102", "BSc Computer Science"),
    ("Emily Clarke", "emily.clarke@student.example.ac.uk", "2400103", "MA Education"),
]


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Load clearly synthetic demo accounts and cases (development only)."""
    if not current_app.config["DEMO_TOOLS_ENABLED"]:
        raise click.ClickException("Demo tools are disabled in this environment.")
    if users_repo.list_users(None, None, 1, 0)[1]:
        raise click.ClickException("The database already has users. Demo data is only loaded into an empty system.")
    now = now_iso()
    people = {}
    enrolled = []
    with transaction("users"):
        for name, email, role, with_mfa in DEMO_STAFF:
            uid = users_repo.insert_user(email, name, hash_password(DEMO_PASSWORDS[role]), role, False, now)
            people[email] = uid
            if with_mfa:
                secret = mfa.new_secret()
                users_repo.store_mfa_secret(uid, encrypt_text(secret), now)
                users_repo.enable_mfa(uid, 0, now)
                enrolled.append((email, secret))
        for name, email, number, course in DEMO_STUDENTS:
            uid = users_repo.insert_user(email, name, hash_password(DEMO_PASSWORDS["student"]), "student", False, now)
            users_repo.insert_student_profile(uid, number, course)
            people[email] = uid

    get = users_repo.get_by_id
    admin = get(people["meera.iyer@staff.example.ac.uk"])
    priya = get(people["priya.nair@staff.example.ac.uk"])
    daniel = get(people["daniel.hughes@staff.example.ac.uk"])
    asha = get(people["asha.verma@student.example.ac.uk"])
    rahul = get(people["rahul.mehta@student.example.ac.uk"])
    emily = get(people["emily.clarke@student.example.ac.uk"])

    def case_row(case_id):
        from .repositories import cases_repo
        return cases_repo.get_case(case_id)

    # 1. Wellbeing case in progress, with a message and an internal note.
    c1, _ = case_service.submit_case(asha, "Wellbeing", "Struggling with exam stress",
                                     "I have been feeling very anxious before my exams and I am not sleeping well. "
                                     "I would like to talk to someone about ways to cope.")
    case_service.assign(admin, case_row(c1), priya.id)
    case_service.change_status(priya, case_row(c1), "In Progress")
    case_service.add_message(priya, case_row(c1), "Thank you for getting in touch, Asha. I have booked a "
                             "wellbeing appointment for you on Tuesday at 11:00. Please let me know if that time works.")
    case_service.add_note(priya, case_row(c1), "Student sounded calm on the phone. Referred to the counselling "
                          "team as a precaution. Follow up after the appointment.")

    # 2. New financial case, not yet assigned.
    case_service.submit_case(asha, "Financial", "Help with rent payment",
                             "My part-time job hours were cut and I cannot pay this month's rent in full. "
                             "Is there a hardship fund I can apply to?")

    # 3. Disability case waiting for the student.
    c3, _ = case_service.submit_case(rahul, "Disability", "Exam adjustments for dyslexia",
                                     "I have dyslexia and would like to ask for extra time in my written exams.")
    case_service.assign(admin, case_row(c3), daniel.id)
    case_service.change_status(daniel, case_row(c3), "In Progress")
    case_service.add_message(daniel, case_row(c3), "Please upload or bring a copy of your diagnostic report so we "
                             "can set up your exam adjustments.")
    case_service.change_status(daniel, case_row(c3), "Awaiting Student")
    case_service.add_note(daniel, case_row(c3), "Adjustment of 25 percent extra time is likely once evidence arrives.")

    # 4. Academic case already closed.
    c4, _ = case_service.submit_case(rahul, "Academic", "Extension request for coursework",
                                     "I was ill for a week and need a short extension for my database coursework.")
    case_service.assign(admin, case_row(c4), priya.id)
    case_service.change_status(priya, case_row(c4), "In Progress")
    case_service.add_message(priya, case_row(c4), "Your extension of seven days has been approved by the module leader.")
    case_service.change_status(priya, case_row(c4), "Closed")

    # 5. Accommodation case closed and archived.
    c5, _ = case_service.submit_case(emily, "Accommodation", "Damp in my student flat",
                                     "There is black mould on the bedroom wall of my flat and the landlord is not replying.")
    case_service.assign(admin, case_row(c5), daniel.id)
    case_service.change_status(daniel, case_row(c5), "In Progress")
    case_service.add_message(daniel, case_row(c5), "The accommodation office has contacted your landlord and a repair is booked.")
    case_service.change_status(daniel, case_row(c5), "Closed")
    case_service.archive(admin, case_row(c5))

    # 6. Another new case for the admin to assign during the demonstration.
    case_service.submit_case(emily, "Other", "Lost student card",
                             "I lost my student card on campus and need it to enter the library.")

    click.echo("Synthetic demo data loaded (no real people or data).")
    click.echo(f"  Students: asha.verma / rahul.mehta / emily.clarke @student.example.ac.uk  password {DEMO_PASSWORDS['student']}")
    click.echo(f"  Staff:    priya.nair / daniel.hughes @staff.example.ac.uk                  password {DEMO_PASSWORDS['staff']}")
    click.echo(f"  Admin:    meera.iyer@staff.example.ac.uk                                    password {DEMO_PASSWORDS['admin']}")
    for email, secret in enrolled:
        click.echo(f"  MFA secret for {email}: {secret}  (or run: flask --app wsgi totp-code {email})")
    click.echo("  daniel.hughes will set up two-step login at the first login.")


@click.command("totp-code")
@with_appcontext
@click.argument("email")
def totp_code(email):
    """Print the current MFA code for a demo account (demo environments only)."""
    if not current_app.config["DEMO_TOOLS_ENABLED"]:
        raise click.ClickException("Demo tools are disabled in this environment.")
    user = users_repo.get_by_email(email.strip().lower())
    if user is None or not user.mfa_secret_enc:
        raise click.ClickException("No MFA secret is stored for that account yet. Open the set-up page first.")
    click.echo(mfa.current_code(decrypt_text(user.mfa_secret_enc)))


# ---------------------------------------------------------------- security maintenance

@click.command("verify-audit")
@with_appcontext
def verify_audit():
    """Check that the audit log hash chain is unbroken."""
    result = verify_chain()
    if result.ok:
        click.echo(f"Audit log intact: {result.checked} entries verified.")
    else:
        raise click.ClickException(f"Audit log altered at entry {result.first_bad_id}: {result.reason}")


@click.command("generate-keys")
@with_appcontext
def generate_keys():
    """Print new random secrets for the .env file (nothing is stored).

    Useful on a running server, for example before a key rotation. On a fresh
    copy use "python -m app.security.keygen" instead, because this command can
    only load once the app already has valid keys.
    """
    for line in new_env_lines():
        click.echo(line)


@click.command("rotate-encryption-key")
@with_appcontext
def rotate_encryption_key():
    """Re-encrypt all stored values with the first key in FIELD_ENCRYPTION_KEYS."""
    count = case_service.rotate_encryption_keys()
    click.echo(f"{count} values re-encrypted with the current primary key. "
               "You can now remove the old key from FIELD_ENCRYPTION_KEYS.")


@click.command("purge-archived")
@with_appcontext
@click.option("--dry-run", is_flag=True, help="Only list the cases that would be deleted.")
def purge_archived(dry_run):
    """Delete archived cases older than the retention period (UK GDPR storage limitation)."""
    years = current_app.config["RETENTION_YEARS_AFTER_ARCHIVE"]
    references = case_service.purge_expired(years, dry_run=dry_run)
    verb = "would be deleted" if dry_run else "deleted"
    click.echo(f"{len(references)} archived case(s) older than {years} years {verb}." +
               (f" {', '.join(references)}" if references else ""))
