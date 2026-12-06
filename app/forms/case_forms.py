# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Forms for support requests, messages, notes, status changes and admin actions.

SelectField only accepts values from its list of choices, so a tampered
category, status or staff id sent from the browser fails validation here, and
the service layer checks the same rule again (defence in depth).
"""

from flask_wtf import FlaskForm
from wtforms import BooleanField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, Regexp

from ..services.case_workflow import CATEGORIES, STATUSES
from .validators import options, NoControlCharacters, normalise_newlines, strip_text


class CaseForm(FlaskForm):
    category = SelectField(
        "What is your request about?",
        choices=options([("", "Choose a category")] + [(c, c) for c in CATEGORIES]),
        validators=[DataRequired(message="Please choose a category.")],
    )
    title = StringField(
        "Short title",
        validators=[DataRequired(), Length(min=5, max=120), NoControlCharacters()],
        filters=[strip_text],
        render_kw={"maxlength": 120},
    )
    description = TextAreaField(
        "Describe your situation",
        validators=[DataRequired(), Length(min=20, max=4000), NoControlCharacters(allow_newlines=True)],
        filters=[normalise_newlines],
        render_kw={"maxlength": 4000, "rows": 8},
    )
    privacy_ack = BooleanField(
        "I understand that my request will be read by the support team as described in the privacy notice.",
        validators=[DataRequired(message="Please confirm before sending your request.")],
    )
    submit = SubmitField("Send request")


class MessageForm(FlaskForm):
    body = TextAreaField(
        "Message",
        validators=[DataRequired(), Length(min=2, max=2000), NoControlCharacters(allow_newlines=True)],
        filters=[normalise_newlines],
        render_kw={"maxlength": 2000, "rows": 4},
    )
    submit = SubmitField("Send message")


class NoteForm(FlaskForm):
    body = TextAreaField(
        "Internal note",
        validators=[DataRequired(), Length(min=2, max=2000), NoControlCharacters(allow_newlines=True)],
        filters=[normalise_newlines],
        render_kw={"maxlength": 2000, "rows": 4},
    )
    submit = SubmitField("Save internal note")


class StatusForm(FlaskForm):
    # Choices are filled per case with only the statuses the workflow allows next.
    status = SelectField("Change status to", choices=[], validators=[DataRequired()])
    submit = SubmitField("Update status")


class AssignForm(FlaskForm):
    staff_id = SelectField("Assign to", coerce=int, choices=[], validators=[DataRequired()])
    submit = SubmitField("Assign case")


class ArchiveForm(FlaskForm):
    confirm = BooleanField(
        "I confirm this closed case can be archived. It will become read-only.",
        validators=[DataRequired(message="Please tick the box to confirm.")],
    )
    submit = SubmitField("Archive case")


class CaseFilterForm(FlaskForm):
    """GET filter form. It changes nothing, so it does not need a CSRF token."""

    class Meta:
        csrf = False

    status = SelectField("Status", choices=options([("", "Any status")] + [(s, s) for s in STATUSES]), validators=[Optional()])
    category = SelectField("Category", choices=options([("", "Any category")] + [(c, c) for c in CATEGORIES]),
                           validators=[Optional()])
    assigned = SelectField("Assigned to", choices=[], validators=[Optional()])
    student_number = StringField("Student ID", validators=[Optional(), Regexp(r"^\d{7}$", message="7 digits")],
                                 filters=[strip_text], render_kw={"maxlength": 7, "inputmode": "numeric"})
    reference = StringField("Reference", validators=[Optional(), Regexp(r"^SR-\d{4}-\d{5}$", message="Format SR-2026-00012")],
                            filters=[lambda v: v.strip().upper() if isinstance(v, str) else v],
                            render_kw={"maxlength": 13, "placeholder": "SR-2026-00012"})
    archived = SelectField("Show", choices=options([("0", "Active cases"), ("1", "Archived cases")]), validators=[Optional()])


class StatusFilterForm(FlaskForm):
    """GET filter for the staff caseload."""

    class Meta:
        csrf = False

    status = SelectField("Status", choices=options([("", "All open statuses")] + [(s, s) for s in STATUSES]),
                         validators=[Optional()])
