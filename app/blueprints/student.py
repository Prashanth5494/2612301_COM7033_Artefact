# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Student area: submit support requests, follow them and reply.

Every route needs a logged-in user with the student role. The case routes go
through case_service, which also checks that the case belongs to this student,
so changing the number in the address bar only gives an "Access denied" page.
"""

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..forms.case_forms import CaseForm, MessageForm
from ..security.access import can_reply, roles_required
from ..services import case_service

bp = Blueprint("student", __name__, url_prefix="/student")


@bp.route("/")
@login_required
@roles_required("student")
def dashboard():
    cases = case_service.list_for_student(current_user)
    open_cases = [c for c in cases if c.status != "Closed" and not c.is_archived]
    waiting = [c for c in cases if c.status == "Awaiting Student" and not c.is_archived]
    return render_template("student/dashboard.html", cases=cases, open_count=len(open_cases), waiting=waiting)


@bp.route("/cases/new", methods=["GET", "POST"])
@login_required
@roles_required("student")
def new_case():
    form = CaseForm()
    if form.validate_on_submit():
        try:
            case_id, reference = case_service.submit_case(
                current_user, form.category.data, form.title.data, form.description.data
            )
        except case_service.CaseActionError as error:
            flash(str(error), "error")
        else:
            flash(f"Thank you. Your request {reference} has been sent to the Student Support Service.", "success")
            return redirect(url_for("student.view_case", case_id=case_id))
    return render_template("student/new_case.html", form=form)


def _render_case(row, form):
    return render_template(
        "student/case_detail.html",
        case=case_service.detail(row),
        messages=case_service.messages(row),
        history=case_service.history(current_user, row),
        form=form,
        can_reply=can_reply(current_user, row),
    )


@bp.route("/cases/<int:case_id>")
@login_required
@roles_required("student")
def view_case(case_id: int):
    row = case_service.view_case(current_user, case_id)
    return _render_case(row, MessageForm())


@bp.route("/cases/<int:case_id>/reply", methods=["POST"])
@login_required
@roles_required("student")
def reply(case_id: int):
    row = case_service.load_case_for(current_user, case_id, "reply to")
    form = MessageForm()
    if form.validate_on_submit():
        moved = case_service.add_message(current_user, row, form.body.data)
        flash("Your message has been sent." + (" Your adviser has been told that you replied." if moved else ""),
              "success")
        return redirect(url_for("student.view_case", case_id=case_id))
    return _render_case(row, form), 400
