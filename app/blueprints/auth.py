# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Registration, login (with MFA) and logout routes.

Each route is thin: it validates the form and calls a service. Rate limits
(Flask-Limiter) are applied to the POST requests that an attacker would
repeat: login, MFA codes and registration (threats T-01, T-02 and T-18).
"""

from flask import Blueprint, abort, current_app, flash, make_response, redirect, render_template, session, url_for
from flask_login import current_user, login_required

from ..audit import AuditAction, record_event
from ..extensions import limiter
from ..forms.auth_forms import LoginForm, MfaCodeForm, RegisterForm
from ..security import mfa
from ..security.crypto import decrypt_text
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
        if result.ok and auth_service.mfa_required(result.user):
            # Password step passed. The second factor is still needed, so the
            # user is not logged in yet.
            auth_service.begin_mfa(result.user)
            if result.user.mfa_enabled:
                return redirect(url_for("auth.mfa_verify"))
            return redirect(url_for("auth.mfa_setup"))
        if result.ok:
            auth_service.complete_login(result.user)
            flash(f"Welcome back, {result.user.full_name}.", "success")
            # Always go to our own dashboard. We never follow a "next" URL from
            # the request, which closes the door on open redirect attacks.
            return redirect(url_for("main.dashboard"))
        flash(auth_service.GENERIC_LOGIN_ERROR, "error")
    return render_template("auth/login.html", form=form)


@bp.route("/mfa", methods=["GET", "POST"])
@limiter.limit(lambda: current_app.config["MFA_RATE_LIMIT"], methods=["POST"])
def mfa_verify():
    user = auth_service.pending_mfa_user()
    if user is None or not user.mfa_enabled:
        flash("Please log in again.", "info")
        return redirect(url_for("auth.login"))
    form = MfaCodeForm()
    if form.validate_on_submit():
        if auth_service.verify_mfa_login(user, form.code.data):
            auth_service.complete_login(user)
            flash(f"Welcome back, {user.full_name}.", "success")
            return redirect(url_for("main.dashboard"))
        if auth_service.pending_mfa_user() is None:  # the account has just been locked
            session.clear()
            flash(auth_service.GENERIC_LOGIN_ERROR, "error")
            return redirect(url_for("auth.login"))
        flash("That code was not accepted. Check the time on your phone and try the newest code.", "error")
    return render_template("auth/mfa_verify.html", form=form)


@bp.route("/mfa/setup", methods=["GET", "POST"])
@limiter.limit(lambda: current_app.config["MFA_RATE_LIMIT"], methods=["POST"])
def mfa_setup():
    """First login of a staff member or admin: set up the authenticator app."""
    user = auth_service.pending_mfa_user()
    if user is None or user.mfa_enabled:
        flash("Please log in again.", "info")
        return redirect(url_for("auth.login"))
    secret = auth_service.get_or_create_mfa_secret(user)
    form = MfaCodeForm()
    if form.validate_on_submit():
        if auth_service.confirm_mfa_setup(user, form.code.data):
            auth_service.complete_login(user)
            flash("Two-step login is now switched on for your account.", "success")
            return redirect(url_for("main.dashboard"))
        flash("That code was not accepted. Make sure you scanned the code shown on this page.", "error")
    return render_template("auth/mfa_setup.html", form=form, secret=secret, during_login=True)


@bp.route("/mfa/qr.png")
def mfa_qr():
    """QR code image for the set-up page. Only the person setting up MFA
    (half-way through login, or logged in on their account page) can get it."""
    user = auth_service.pending_mfa_user()
    if user is None and current_user.is_authenticated:
        user = current_user._get_current_object()
    if user is None or user.mfa_enabled or not user.mfa_secret_enc:
        abort(404)
    uri = mfa.provisioning_uri(decrypt_text(user.mfa_secret_enc), user.email, current_app.config["MFA_ISSUER"])
    response = make_response(mfa.qr_png(uri))
    response.headers["Content-Type"] = "image/png"
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    # POST only, with a CSRF token: another site cannot log a user out.
    record_event(AuditAction.LOGOUT, user=current_user._get_current_object())
    end_session(rotate_token=True)  # old copies of the cookie stop working
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
