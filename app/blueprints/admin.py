# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Administrator area: oversight, case assignment and archiving, user
management and the audit log.

Every route needs the admin role. Admins can read cases (including internal
notes) but do not do casework themselves: they cannot change a status or
write notes. This keeps oversight and casework separate (separation of duties).
"""

from datetime import timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..audit import AuditAction, record_event, verify_chain
from ..forms.admin_forms import AuditFilterForm, ConfirmForm, CreateUserForm, RoleForm, UserFilterForm
from ..forms.validators import options
from ..forms.case_forms import ArchiveForm, AssignForm, CaseFilterForm
from ..repositories import audit_repo, users_repo
from ..security.access import can_archive, can_assign, roles_required
from ..services import case_service, user_service

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
@login_required
@roles_required("admin")
def require_admin():
    """Runs before every route in this blueprint: one guard for the whole area,
    so a new admin page can never be added without protection by mistake."""
    return None


def _page() -> int:
    return max(request.args.get("page", 1, type=int) or 1, 1)


def _total_pages(total: int, size: int) -> int:
    return max((total + size - 1) // size, 1)


# ---------------------------------------------------------------- overview

@bp.route("/")
def dashboard():
    overview = case_service.admin_overview()
    return render_template("admin/dashboard.html", overview=overview, recent=audit_repo.recent(8))


# ---------------------------------------------------------------- cases

@bp.route("/cases")
def cases():
    staff = users_repo.list_active_staff()
    form = CaseFilterForm(request.args)
    form.assigned.choices = options([("", "Anyone"), ("none", "Unassigned")] + [(str(s.id), s.full_name) for s in staff])
    filters = {"archived": False, "assign_mode": "any"}
    if form.validate():
        filters["archived"] = form.archived.data == "1"
        filters["status"] = form.status.data or None
        filters["category"] = form.category.data or None
        filters["reference"] = form.reference.data or None
        if form.assigned.data == "none":
            filters["assign_mode"] = "none"
        elif form.assigned.data:
            filters["assign_mode"], filters["staff_id"] = "staff", int(form.assigned.data)
        if form.student_number.data:
            student = users_repo.get_by_student_number(form.student_number.data)
            filters["student_id"] = student.id if student else -1  # -1 matches nothing
    page, size = _page(), 15
    results, total = case_service.search(filters, page, size)
    params = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("admin/cases.html", cases=results, form=form, total=total, page=page,
                           total_pages=_total_pages(total, size), params=params)


def _render_case(row, assign_form=None, archive_form=None, code=200):
    detail = case_service.detail(row)
    if assign_form is None:
        assign_form = AssignForm()
    assign_form.staff_id.choices = options([(s.id, s.full_name) for s in users_repo.list_active_staff()])
    return render_template(
        "admin/case_detail.html",
        case=detail,
        messages=case_service.messages(row),
        notes=case_service.staff_notes(current_user, row),
        history=case_service.history(current_user, row),
        assign_form=assign_form if can_assign(current_user, row) else None,
        archive_form=(archive_form or ArchiveForm()) if can_archive(current_user, row) else None,
        note_form=None,  # admins read notes but do not write them
    ), code


@bp.route("/cases/<int:case_id>")
def view_case(case_id: int):
    return _render_case(case_service.view_case(current_user, case_id))


@bp.route("/cases/<int:case_id>/assign", methods=["POST"])
def assign_case(case_id: int):
    row = case_service.load_case_for(current_user, case_id, "assign")
    form = AssignForm()
    form.staff_id.choices = options([(s.id, s.full_name) for s in users_repo.list_active_staff()])
    if form.validate_on_submit():
        try:
            case_service.assign(current_user, row, form.staff_id.data)
        except case_service.CaseActionError as error:
            flash(str(error), "error")
        else:
            flash("Case assigned. It now appears in the staff member's caseload.", "success")
            return redirect(url_for("admin.view_case", case_id=case_id))
    return _render_case(row, assign_form=form, code=400)


@bp.route("/cases/<int:case_id>/archive", methods=["POST"])
def archive_case(case_id: int):
    row = case_service.load_case_for(current_user, case_id, "archive")
    form = ArchiveForm()
    if form.validate_on_submit():
        try:
            case_service.archive(current_user, row)
        except case_service.CaseActionError as error:
            flash(str(error), "error")
        else:
            flash("Case archived. It is now read-only and kept for the retention period.", "success")
            return redirect(url_for("admin.view_case", case_id=case_id))
    return _render_case(row, archive_form=form, code=400)


# ---------------------------------------------------------------- users

@bp.route("/users")
def users():
    form = UserFilterForm(request.args)
    role = (form.role.data or None) if form.validate() else None
    active = int(form.active.data) if form.active.data in ("0", "1") else None
    page, size = _page(), 20
    items, total = user_service.list_users(role, active, page, size)
    params = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("admin/users.html", users=items, form=form, total=total, page=page,
                           total_pages=_total_pages(total, size), params=params)


@bp.route("/users/new", methods=["GET", "POST"])
def new_user():
    form = CreateUserForm()
    if form.validate_on_submit():
        try:
            user_id, temporary = user_service.create_staff_account(
                current_user, form.full_name.data, form.email.data, form.role.data
            )
        except user_service.UserAdminError as error:
            flash(str(error), "error")
        else:
            # The temporary password is shown once on this page (not flashed,
            # because flash messages are stored in the session cookie).
            return render_template("admin/temporary_password.html", user=users_repo.get_by_id(user_id),
                                   temporary=temporary, created=True)
    return render_template("admin/user_new.html", form=form)


@bp.route("/users/<int:user_id>")
def user_detail(user_id: int):
    target = users_repo.get_by_id(user_id)
    if target is None:
        abort(404)
    role_form = RoleForm(role="admin" if target.role == "staff" else "staff")
    return render_template("admin/user_detail.html", target=target, role_form=role_form, confirm_form=ConfirmForm())


def _user_action(user_id: int, action, success_message: str):
    form = ConfirmForm()
    if not form.validate_on_submit():
        abort(400)
    try:
        action()
    except user_service.UserAdminError as error:
        flash(str(error), "error")
    else:
        flash(success_message, "success")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@bp.route("/users/<int:user_id>/role", methods=["POST"])
def change_role(user_id: int):
    form = RoleForm()
    if form.validate_on_submit():
        try:
            user_service.change_role(current_user, user_id, form.role.data)
        except user_service.UserAdminError as error:
            flash(str(error), "error")
        else:
            flash("Role changed. The user's open sessions have been ended.", "success")
    else:
        flash("Please choose a valid role.", "error")
    return redirect(url_for("admin.user_detail", user_id=user_id))


@bp.route("/users/<int:user_id>/deactivate", methods=["POST"])
def deactivate_user(user_id: int):
    return _user_action(user_id, lambda: user_service.set_active(current_user, user_id, False),
                        "Account deactivated. The user has been signed out and cannot log in.")


@bp.route("/users/<int:user_id>/activate", methods=["POST"])
def activate_user(user_id: int):
    return _user_action(user_id, lambda: user_service.set_active(current_user, user_id, True),
                        "Account reactivated.")


@bp.route("/users/<int:user_id>/unlock", methods=["POST"])
def unlock_user(user_id: int):
    return _user_action(user_id, lambda: user_service.unlock(current_user, user_id), "Account unlocked.")


@bp.route("/users/<int:user_id>/reset-mfa", methods=["POST"])
def reset_mfa(user_id: int):
    return _user_action(user_id, lambda: user_service.reset_mfa(current_user, user_id),
                        "Two-step login has been reset. The user will set it up again at the next login.")


@bp.route("/users/<int:user_id>/reset-password", methods=["POST"])
def reset_password(user_id: int):
    form = ConfirmForm()
    if not form.validate_on_submit():
        abort(400)
    try:
        temporary = user_service.reset_password(current_user, user_id)
    except user_service.UserAdminError as error:
        flash(str(error), "error")
        return redirect(url_for("admin.user_detail", user_id=user_id))
    return render_template("admin/temporary_password.html", user=users_repo.get_by_id(user_id),
                           temporary=temporary, created=False)


# ---------------------------------------------------------------- audit log

@bp.route("/audit")
def audit_log():
    form = AuditFilterForm(request.args)
    form.action.choices = options([("", "Any action")] + [(a, a) for a in audit_repo.distinct_actions()])
    filters = {}
    if form.validate():
        filters = {
            "action": form.action.data or None,
            "outcome": form.outcome.data or None,
            "actor": form.actor.data or None,
            "date_from": form.date_from.data.isoformat() if form.date_from.data else None,
            # "to" date is inclusive: compare with the start of the next day.
            "date_to": (form.date_to.data + timedelta(days=1)).isoformat() if form.date_to.data else None,
        }
    page, size = _page(), 25
    entries, total = audit_repo.list_entries(filters, size, (page - 1) * size)
    record_event(AuditAction.AUDIT_VIEWED, details=f"page {page}")
    params = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("admin/audit.html", entries=entries, form=form, total=total, page=page,
                           total_pages=_total_pages(total, size), params=params)


@bp.route("/audit/verify", methods=["POST"])
def verify_audit():
    form = ConfirmForm()
    if not form.validate_on_submit():
        abort(400)
    result = verify_chain()
    record_event(AuditAction.AUDIT_VERIFIED, outcome="success" if result.ok else "failure",
                 details=f"{result.checked} entries checked" + ("" if result.ok else f"; problem at entry {result.first_bad_id}"))
    if result.ok:
        flash(f"Audit log intact: all {result.checked} entries verified. No changes or deletions were found.", "success")
    else:
        flash(f"Warning: the audit log has been altered at entry {result.first_bad_id} ({result.reason}). "
              "Report this to IT Security immediately.", "error")
    return redirect(url_for("admin.audit_log"))
