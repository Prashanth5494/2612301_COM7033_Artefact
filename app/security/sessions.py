# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Session handling: loading the user, starting and ending sessions, timeouts.

Threat T-03 (session hijacking, fixation and reuse) is handled here:
  * start_session() clears the old session before logging in (no fixation)
  * the user loader rejects a cookie whose session token was rotated, so
    logout really ends the session on the server side
  * enforce_session_rules() ends sessions after 20 minutes idle or 8 hours in
    total, using times stored in the signed session, not only the cookie expiry
  * authenticated pages are sent with Cache-Control: no-store, so the back
    button on a shared computer does not show case data after logout
"""

import hmac
from datetime import timedelta

from flask import current_app, flash, redirect, request, session, url_for
from flask_login import current_user, login_user, logout_user

from ..repositories import users_repo
from ..utils import now_iso, parse_iso, utc_now

# Pages a user may still open while a password change is being forced.
_ALLOWED_DURING_PASSWORD_CHANGE = {"account.change_password", "auth.logout", "static", "main.privacy"}


def load_user(identity: str):
    """Flask-Login user loader. Runs on every request with a session cookie.

    The identity is "<user id>:<session token>". The user is read again from
    users.db, so a deactivation or role change takes effect at once.
    """
    try:
        raw_id, token = identity.split(":", 1)
        user_id = int(raw_id)
    except (ValueError, AttributeError):
        return None
    user = users_repo.get_by_id(user_id)
    if user is None or not user.is_active:
        return None
    # compare_digest takes the same time whatever the input, so the token
    # cannot be guessed one character at a time by measuring response times.
    if not hmac.compare_digest(user.session_token, token):
        return None
    return user


def start_session(user) -> None:
    """Begin a fresh authenticated session for this user."""
    session.clear()  # anything stored before login (including a planted session) is dropped
    login_user(user, remember=False, fresh=True)
    session.permanent = True  # cookie lifetime = PERMANENT_SESSION_LIFETIME (idle limit)
    stamp = now_iso()
    session["login_at"] = stamp
    session["last_seen"] = stamp


def end_session(rotate_token: bool = True) -> None:
    """Log the current user out. Rotating the token kills every copy of the cookie."""
    if rotate_token and current_user.is_authenticated:
        users_repo.rotate_session_token(current_user.id, now_iso())
    logout_user()
    session.clear()


def enforce_session_rules():
    """before_request hook: timeouts and forced password change."""
    if request.endpoint == "static" or not current_user.is_authenticated:
        return None

    now = utc_now()
    last_seen = parse_iso(session.get("last_seen"))
    login_at = parse_iso(session.get("login_at"))
    idle_limit = timedelta(minutes=current_app.config["SESSION_IDLE_MINUTES"])
    absolute_limit = timedelta(hours=current_app.config["SESSION_ABSOLUTE_HOURS"])

    if last_seen is None or login_at is None or now - last_seen > idle_limit or now - login_at > absolute_limit:
        from ..audit import AuditAction, record_event

        record_event(AuditAction.SESSION_EXPIRED, user=current_user._get_current_object())
        # The old cookie is already useless (its times are signed), so other
        # devices of the same user do not need to be logged out here.
        end_session(rotate_token=False)
        flash("Your session has ended because it was inactive for too long. Please log in again.", "info")
        return redirect(url_for("auth.login"))

    session["last_seen"] = now_iso()

    if current_user.must_change_password and request.endpoint not in _ALLOWED_DURING_PASSWORD_CHANGE:
        flash("Please choose a new password before you continue.", "warning")
        return redirect(url_for("account.change_password"))
    return None


def add_no_store_headers(response):
    """after_request hook: never let the browser or a proxy cache private pages,
    and ask search engines not to index this private service at all."""
    if current_user.is_authenticated or request.path.startswith(("/auth", "/account")):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


def init_sessions(app, login_manager) -> None:
    login_manager.user_loader(load_user)
    app.before_request(enforce_session_rules)
    app.after_request(add_no_store_headers)
