# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Error pages that never reveal internal details.

Users see a short, friendly message and a way back. The technical detail
(stack trace) of an unexpected error goes only to the log file. This follows
the Week 5 rule: "Return generic error messages to users, log technical
details securely, never display stack traces".
"""

from flask import render_template
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException, SecurityError

ERROR_TEXT = {
    400: ("Bad request", "The request could not be understood. Please go back and try again."),
    401: ("Please log in", "You need to log in to view this page."),
    403: ("Access denied", "You do not have permission to view this page or record."),
    404: ("Page not found", "The page or record you asked for does not exist."),
    405: ("Not allowed", "This action is not allowed here."),
    413: ("Too much data", "The information you sent is too large. Please shorten it and try again."),
    429: ("Too many requests", "You have made too many requests in a short time. Please wait a minute and try again."),
    500: ("Something went wrong", "An unexpected error happened. It has been logged. Please try again later."),
}


def _render(code: int):
    title, message = ERROR_TEXT.get(code, ERROR_TEXT[500])
    return render_template("errors/error.html", code=code, title=title, message=message), code


def register_error_handlers(app) -> None:
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        # A missing or wrong CSRF token is treated as a possible attack.
        _audit_safely("CSRF_REJECTED", "failure", details=error.description)
        app.logger.warning("CSRF token rejected: %s", error.description)
        title = "Form expired or invalid"
        message = "For your security this form could not be accepted. Please go back, refresh the page and try again."
        return render_template("errors/error.html", code=400, title=title, message=message), 400

    @app.errorhandler(SecurityError)
    def handle_untrusted_host(_error):
        # The Host header is not in TRUSTED_HOSTS. No URLs can be built for an
        # untrusted host, so a short plain text answer is returned instead of
        # the normal page template.
        app.logger.warning("Request refused: untrusted Host header")
        return "Bad request", 400, {"Content-Type": "text/plain; charset=utf-8"}

    @app.errorhandler(429)
    def handle_rate_limit(_error):
        _audit_safely("RATE_LIMITED", "denied")
        app.logger.warning("Rate limit reached")
        return _render(429)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return _render(error.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # Full stack trace to the log file only. The user gets a generic page.
        app.logger.exception("Unhandled error: %s", type(error).__name__)
        return _render(500)


def _audit_safely(action: str, outcome: str, details: str | None = None) -> None:
    """Record a security event without ever breaking the error page itself."""
    try:
        from .audit import record_event

        record_event(action, outcome=outcome, details=details)
    except Exception:  # noqa: BLE001 - the error page must still be shown
        from flask import current_app

        current_app.logger.exception("Could not write audit entry for %s", action)
