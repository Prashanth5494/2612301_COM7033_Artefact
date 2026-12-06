# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Forms for registration, login, MFA and password change."""

from flask import current_app
from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, ValidationError

from .validators import CourseName, NoControlCharacters, PasswordPolicy, PersonName, strip_text


class RegisterForm(FlaskForm):
    """Student self-registration. There is deliberately no role field."""

    full_name = StringField(
        "Full name",
        validators=[DataRequired(), Length(min=2, max=100), NoControlCharacters(), PersonName()],
        filters=[strip_text],
        render_kw={"autocomplete": "name", "maxlength": 100},
    )
    student_number = StringField(
        "Student ID",
        validators=[DataRequired(), Regexp(r"^\d{7}$", message="Your student ID is the 7-digit number on your student card.")],
        filters=[strip_text],
        render_kw={"inputmode": "numeric", "maxlength": 7, "autocomplete": "off"},
    )
    course = StringField(
        "Course",
        validators=[DataRequired(), Length(min=2, max=120), NoControlCharacters(), CourseName()],
        filters=[strip_text],
        render_kw={"maxlength": 120},
    )
    email = EmailField(
        "University email address",
        validators=[DataRequired(), Length(max=254), Email(message="Enter a valid email address.")],
        filters=[strip_text],
        render_kw={"autocomplete": "email", "maxlength": 254},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), PasswordPolicy(email_field="email", student_field="student_number")],
        render_kw={"autocomplete": "new-password", "maxlength": 64},
    )
    confirm_password = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", message="The two passwords do not match.")],
        render_kw={"autocomplete": "new-password", "maxlength": 64},
    )
    privacy_ack = BooleanField(
        "I have read the privacy notice and understand how my information will be used.",
        validators=[DataRequired(message="Please confirm that you have read the privacy notice.")],
    )
    submit = SubmitField("Create account")

    def validate_email(self, field):
        """Only the university's student email domain may self-register (if configured)."""
        domain = current_app.config.get("STUDENT_EMAIL_DOMAIN")
        if domain and not field.data.lower().endswith("@" + domain):
            raise ValidationError(f"Please use your university email address ending in @{domain}.")


class LoginForm(FlaskForm):
    email = EmailField(
        "Email address",
        validators=[DataRequired(), Length(max=254)],
        filters=[strip_text],
        render_kw={"autocomplete": "username", "maxlength": 254},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(max=128)],
        render_kw={"autocomplete": "current-password", "maxlength": 128},
    )
    submit = SubmitField("Log in")


class MfaCodeForm(FlaskForm):
    code = StringField(
        "6-digit code from your authenticator app",
        validators=[DataRequired(), Regexp(r"^\d{6}$", message="Enter the 6 digits shown in your app.")],
        filters=[lambda v: v.replace(" ", "") if isinstance(v, str) else v],
        render_kw={"inputmode": "numeric", "autocomplete": "one-time-code", "maxlength": 7},
    )
    submit = SubmitField("Verify")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "Current password",
        validators=[DataRequired(), Length(max=128)],
        render_kw={"autocomplete": "current-password"},
    )
    new_password = PasswordField(
        "New password",
        validators=[DataRequired(), PasswordPolicy()],
        render_kw={"autocomplete": "new-password", "maxlength": 64},
    )
    confirm_password = PasswordField(
        "Confirm new password",
        validators=[DataRequired(), EqualTo("new_password", message="The two passwords do not match.")],
        render_kw={"autocomplete": "new-password", "maxlength": 64},
    )
    submit = SubmitField("Change password")

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Read by PasswordPolicy so the new password cannot contain these.
        self.user_email = user.email
        self.user_student_number = user.student_number

    def validate_new_password(self, field):
        if field.data and field.data == self.current_password.data:
            raise ValidationError("The new password must be different from the current one.")
