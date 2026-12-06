# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Public pages: home page and privacy notice, plus the role-based dashboard redirect."""

from flask import Blueprint, abort, redirect, render_template, url_for
from flask_login import current_user, login_required

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    # Logged-in users go straight to their own dashboard.
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("main/index.html")


@bp.route("/privacy")
def privacy():
    # Transparency (UK GDPR Articles 5 and 13): explain what we collect and why.
    return render_template("main/privacy.html")


@bp.route("/dashboard")
@login_required
def dashboard():
    """Send each role to its own home page. Unknown roles get no access."""
    targets = {
        "student": "student.dashboard",
        "staff": "staff.dashboard",
        "admin": "admin.dashboard",
    }
    target = targets.get(getattr(current_user, "role", None))
    if target is None:
        abort(403)
    return redirect(url_for(target))
