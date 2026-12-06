# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Third-party security extensions, created once and attached in create_app().

Each extension handles one well-known problem with code that many people have
already reviewed, which is safer than writing the same logic by hand:

* Flask-Login   - keeps track of the logged-in user and protects the session
* Flask-WTF     - CSRF tokens on every form
* Flask-Limiter - rate limits against brute force and flooding
* Flask-Talisman - security headers, Content Security Policy and HTTPS
"""

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_talisman import Talisman
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect()

login_manager = LoginManager()
# "strong" drops the session if the browser or IP address suddenly changes,
# which makes a stolen cookie much harder to use from another machine.
login_manager.session_protection = "strong"
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "info"

# The key is the client IP address. Behind a reverse proxy, ProxyFix (set up in
# create_app) makes sure this is the real client address and not the proxy.
limiter = Limiter(key_func=get_remote_address, default_limits=[])

talisman = Talisman()

# Content Security Policy: only our own scripts, styles and images may load.
# There is no inline JavaScript anywhere in the templates, so 'unsafe-inline'
# is never needed. This stops injected <script> tags from running (XSS).
CONTENT_SECURITY_POLICY = {
    "default-src": "'self'",
    "script-src": "'self'",
    "style-src": "'self'",
    "img-src": "'self'",
    "font-src": "'self'",
    "connect-src": "'self'",
    "object-src": "'none'",
    "base-uri": "'none'",  # no <base> tag is used, so none is allowed (ASVS 5.0 v5.0.0-3.4.3)
    "form-action": "'self'",
    "frame-ancestors": "'none'",
}

# Browser features the app never uses are switched off.
PERMISSIONS_POLICY = {
    "geolocation": "()",
    "camera": "()",
    "microphone": "()",
    "payment": "()",
    "usb": "()",
}


def init_talisman(app) -> None:
    """Attach Talisman with settings taken from the app configuration."""
    talisman.init_app(
        app,
        force_https=app.config["FORCE_HTTPS"],
        strict_transport_security=app.config["HSTS_ENABLED"],
        strict_transport_security_max_age=31536000,  # one year
        session_cookie_secure=app.config["SESSION_COOKIE_SECURE"],
        session_cookie_http_only=True,
        content_security_policy=CONTENT_SECURITY_POLICY,
        frame_options="DENY",
        referrer_policy="strict-origin-when-cross-origin",
        permissions_policy=PERMISSIONS_POLICY,
        x_content_type_options=True,
    )
