# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Support staff area: the caseload of assigned cases and case handling.

Staff can only open cases assigned to them (object-level check in
case_service). They can change status through the workflow, write messages
the student can see, and write internal notes the student can never see.
"""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..forms.validators import options
from ..forms.case_forms import MessageForm, NoteForm, StatusFilterForm, StatusForm
from ..repositories import cases_repo
from ..security.access import roles_required
from ..services import case_service, case_workflow

bp = Blueprint("staff", __name__, url_prefix="/staff")


@bp.route("/")
@login_required
@roles_required("staff")
def dashboard():
    form = StatusFilterForm(request.args)
    status = form.status.data if form.validate() and form.status.data else None
    cases = case_service.list_for_staff(current_user, status)
    counts = cases_repo.count_by_status(current_user.id)
    return render_template("staff/dashboard.html", cases=cases, form=form,
                           counts={s: counts.get(s, 0) for s in case_workflow.STATUSES})


def _render_case(row, status_form=None, message_form=None, note_form=None, code=200):
    detail = case_service.detail(row)
    if status_form is None:
        status_form = StatusForm()
    status_form.status.choices = options([(s, s) for s in detail.allowed_statuses])
    return render_template(
        "staff/case_detail.html",
        case=detail,
        messages=case_service.messages(row),
        notes=case_service.staff_notes(current_user, row),
        history=case_service.history(current_user, row),
        status_form=status_form,
        message_form=message_form or MessageForm(),
        note_form=note_form or NoteForm(),
    ), code


@bp.route("/cases/<int:case_id>")
@login_required
@roles_required("staff")
def view_case(case_id: int):
    row = case_service.view_case(current_user, case_id)
    return _render_case(row)


@bp.route("/cases/<int:case_id>/status", methods=["POST"])
@login_required
@roles_required("staff")
def change_status(case_id: int):
    row = case_service.load_case_for(current_user, case_id, "change the status of")
    form = StatusForm()
    # Only the next steps allowed by the workflow are valid choices. A value
    # typed into a tampered request fails here, and again in the service.
    form.status.choices = options([(s, s) for s in case_workflow.allowed_next(row["status"])])
    if form.validate_on_submit():
        try:
            case_service.change_status(current_user, row, form.status.data)
        except case_workflow.InvalidTransition as error:
            flash(str(error), "error")
        else:
            flash(f"Status changed to {form.status.data}.", "success")
            return redirect(url_for("staff.view_case", case_id=case_id))
    else:
        flash("That status change is not allowed for this case.", "error")
    return _render_case(row, status_form=form, code=400)


@bp.route("/cases/<int:case_id>/message", methods=["POST"])
@login_required
@roles_required("staff")
def add_message(case_id: int):
    row = case_service.load_case_for(current_user, case_id, "reply to")
    form = MessageForm()
    if form.validate_on_submit():
        case_service.add_message(current_user, row, form.body.data)
        flash("Message sent. The student can now see it.", "success")
        return redirect(url_for("staff.view_case", case_id=case_id))
    return _render_case(row, message_form=form, code=400)


@bp.route("/cases/<int:case_id>/note", methods=["POST"])
@login_required
@roles_required("staff")
def add_note(case_id: int):
    row = case_service.load_case_for(current_user, case_id, "add an internal note to")
    form = NoteForm()
    if form.validate_on_submit():
        case_service.add_note(current_user, row, form.body.data)
        flash("Internal note saved. It is not visible to the student.", "success")
        return redirect(url_for("staff.view_case", case_id=case_id))
    return _render_case(row, note_form=form, code=400)
