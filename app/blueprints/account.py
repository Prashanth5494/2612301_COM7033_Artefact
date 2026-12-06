"""Pages every logged-in user has: profile and password change."""

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..forms.auth_forms import ChangePasswordForm
from ..repositories import users_repo
from ..security.sessions import end_session, start_session
from ..services import auth_service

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
