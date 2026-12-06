# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Forms for the administrator area."""

from flask_wtf import FlaskForm
from wtforms import DateField, EmailField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Optional

from .validators import options, NoControlCharacters, PersonName, strip_text


class CreateUserForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=100), NoControlCharacters(), PersonName()],
                            filters=[strip_text], render_kw={"maxlength": 100})
    email = EmailField("Work email address", validators=[DataRequired(), Length(max=254), Email()],
                       filters=[strip_text], render_kw={"maxlength": 254})
    role = SelectField("Role", choices=options([("staff", "Support staff"), ("admin", "Administrator")]),
                       validators=[DataRequired()])
    submit = SubmitField("Create account")


class RoleForm(FlaskForm):
    role = SelectField("New role", choices=options([("staff", "Support staff"), ("admin", "Administrator")]),
                       validators=[DataRequired()])
    submit = SubmitField("Change role")


class ConfirmForm(FlaskForm):
    """A button that changes something: it carries only the CSRF token."""

    submit = SubmitField("Confirm")


class UserFilterForm(FlaskForm):
    class Meta:
        csrf = False

    role = SelectField("Role", choices=options([("", "All roles"), ("student", "Students"), ("staff", "Staff"), ("admin", "Admins")]),
                       validators=[Optional()])
    active = SelectField("Status", choices=options([("", "Active and deactivated"), ("1", "Active"), ("0", "Deactivated")]),
                         validators=[Optional()])


class AuditFilterForm(FlaskForm):
    class Meta:
        csrf = False

    action = SelectField("Action", choices=[], validators=[Optional()])
    outcome = SelectField("Outcome", choices=options([("", "Any outcome"), ("success", "Success"), ("failure", "Failure"),
                                              ("denied", "Denied")]), validators=[Optional()])
    actor = StringField("User (email contains)", validators=[Optional(), Length(max=100), NoControlCharacters()],
                        filters=[strip_text], render_kw={"maxlength": 100})
    date_from = DateField("From date", validators=[Optional()])
    date_to = DateField("To date", validators=[Optional()])
