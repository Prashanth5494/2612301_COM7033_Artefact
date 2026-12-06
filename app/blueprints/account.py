# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Pages every logged-in user has: profile, password change and MFA set-up."""

import json

from flask import Blueprint, flash, make_response, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..forms.auth_forms import ChangePasswordForm, MfaCodeForm
from ..repositories import users_repo
from ..security.sessions import end_session, start_session
from ..services import auth_service, case_service

bp = Blueprint("account", __name__, url_prefix="/account")


@bp.route("/")
@login_required
def profile():
    return render_template("account/profile.html")


@bp.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    user = current_user._get_current_object()
    form = ChangePasswordForm(user)
    if form.validate_on_submit():
        if auth_service.change_password(user, form.current_password.data, form.new_password.data):
            # The password change rotated the session token, which ends every
            # session of this user. Start a fresh one for this browser only.
            start_session(users_repo.get_by_id(user.id))
            flash("Your password has been changed. Any other sessions have been signed out.", "success")
            return redirect(url_for("account.profile"))
        if users_repo.get_by_id(user.id).is_locked():
            end_session(rotate_token=True)
            flash(auth_service.GENERIC_LOGIN_ERROR, "error")
            return redirect(url_for("auth.login"))
        form.current_password.errors.append("Your current password is not correct.")
    return render_template("account/change_password.html", form=form)


@bp.route("/mfa", methods=["GET", "POST"])
@login_required
def mfa_setup():
    """Students can switch on two-step login themselves (staff and admins
    already set it up at their first login)."""
    user = current_user._get_current_object()
    if user.mfa_enabled:
        flash("Two-step login is already switched on.", "info")
        return redirect(url_for("account.profile"))
    secret = auth_service.get_or_create_mfa_secret(user)
    form = MfaCodeForm()
    if form.validate_on_submit():
        if auth_service.confirm_mfa_setup(user, form.code.data):
            flash("Two-step login is now switched on. You will be asked for a code each time you log in.", "success")
            return redirect(url_for("account.profile"))
        flash("That code was not accepted. Make sure you scanned the code shown on this page.", "error")
    return render_template("auth/mfa_setup.html", form=form, secret=secret, during_login=False)


@bp.route("/export", methods=["POST"])
@login_required
def export_data():
    """Right of access: give the user a copy of their own data (UK GDPR Article 15).

    POST with a CSRF token, so another site cannot trigger a download, and
    no-store so the file is not kept in a shared cache.
    """
    data = case_service.export_personal_data(current_user._get_current_object())
    response = make_response(json.dumps(data, indent=2, ensure_ascii=False))
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    response.headers["Content-Disposition"] = f'attachment; filename="my-support-data-{data["generated_at"][:10]}.json"'
    response.headers["Cache-Control"] = "no-store"
    return response
