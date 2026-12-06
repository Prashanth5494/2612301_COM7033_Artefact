# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""The User model used by Flask-Login.

A User is built fresh from users.db on every request (see the user loader in
app/security/sessions.py), so a role change or deactivation by an admin takes
effect on the very next click.
"""

from dataclasses import dataclass, field

from flask_login import UserMixin

from .utils import parse_iso, utc_now

ROLES = ("student", "staff", "admin")


@dataclass
class User(UserMixin):
    id: int
    email: str
    full_name: str
    # repr=False keeps secrets out of logs and error messages if a User is ever printed.
    password_hash: str = field(repr=False)
    role: str = ""
    active_flag: int = 1
    failed_login_count: int = 0
    locked_until: str | None = None
    must_change_password: int = 0
    mfa_enabled: int = 0
    mfa_secret_enc: str | None = field(default=None, repr=False)
    mfa_last_timestep: int | None = None
    session_token: str = field(default="", repr=False)
    created_at: str = ""
    updated_at: str = ""
    last_login_at: str | None = None
    student_number: str | None = None
    course: str | None = None

    @classmethod
    def from_row(cls, row) -> "User":
        return cls(
            id=row["id"],
            email=row["email"],
            full_name=row["full_name"],
            password_hash=row["password_hash"],
            role=row["role"],
            active_flag=row["is_active"],
            failed_login_count=row["failed_login_count"],
            locked_until=row["locked_until"],
            must_change_password=row["must_change_password"],
            mfa_enabled=row["mfa_enabled"],
            mfa_secret_enc=row["mfa_secret_enc"],
            mfa_last_timestep=row["mfa_last_timestep"],
            session_token=row["session_token"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            last_login_at=row["last_login_at"],
            student_number=row["student_number"],
            course=row["course"],
        )

    # Flask-Login reads this. login_user() refuses inactive accounts.
    @property
    def is_active(self) -> bool:
        return bool(self.active_flag)

    def get_id(self) -> str:
        """Identity stored in the session cookie.

        It contains the random session_token as well as the id. When the token
        is rotated (logout, password change, role change, deactivation), every
        old cookie stops matching and is rejected by the user loader. This gives
        us server-side logout even though Flask keeps the session in a cookie.
        """
        return f"{self.id}:{self.session_token}"

    def is_locked(self, now=None) -> bool:
        until = parse_iso(self.locked_until)
        return until is not None and until > (now or utc_now())

    @property
    def is_student(self) -> bool:
        return self.role == "student"

    @property
    def is_staff(self) -> bool:
        return self.role == "staff"

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"
