"""Registration, login and logout routes.

Each route is thin: it validates the form and calls a service. Rate limits
(Flask-Limiter) are applied to the POST requests that an attacker would
repeat: login and registration (threats T-01 and T-18).
"""

from flask import Blueprint, current_app, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..audit import AuditAction, record_event
from ..extensions import limiter
from ..forms.auth_forms import LoginForm, RegisterForm
from ..security.sessions import end_session
from ..services import auth_service, user_service

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/register", methods=["GET", "POST"])
@limiter.limit(lambda: current_app.config["REGISTER_RATE_LIMIT"], methods=["POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        try:
            user_service.register_student(
                full_name=form.full_name.data,
                email=form.email.data,
                student_number=form.student_number.data,
                course=form.course.data,
                password=form.password.data,
            )
        except user_service.DuplicateAccountError:
            # The same message covers a used email and a used student ID, so
            # the form does not confirm which one is already registered.
            flash("We could not create an account with these details. If you already have an account, "
                  "please log in, or contact the Student Support Service.", "error")
        else:
            flash("Your account has been created. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit(lambda: current_app.config["LOGIN_RATE_LIMIT"], methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        result = auth_service.authenticate(form.email.data, form.password.data)
        if result.ok:
            auth_service.complete_login(result.user)
            flash(f"Welcome back, {result.user.full_name}.", "success")
            # Always go to our own dashboard. We never follow a "next" URL from
            # the request, which closes the door on open redirect attacks.
            return redirect(url_for("main.dashboard"))
        flash(auth_service.GENERIC_LOGIN_ERROR, "error")
    return render_template("auth/login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    # POST only, with a CSRF token: another site cannot log a user out.
    record_event(AuditAction.LOGOUT, user=current_user._get_current_object())
    end_session(rotate_token=True)  # old copies of the cookie stop working
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
