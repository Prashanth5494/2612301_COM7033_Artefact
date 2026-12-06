# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Student Support Case Management System - application factory.

create_app() builds a fresh Flask app every time it is called. Tests use this
to get an app with its own temporary databases and keys, and production uses
it with real settings. Nothing is created at import time, which keeps the
modules easy to test and avoids global state.
"""

import os
from datetime import timedelta

from flask import Flask
from flask_wtf.csrf import generate_csrf
from markupsafe import Markup
from werkzeug.middleware.proxy_fix import ProxyFix

from . import db
from .config import get_config
from .extensions import csrf, init_talisman, limiter, login_manager
from .logging_setup import configure_logging
from .security.crypto import init_cipher
from .security.sessions import init_sessions
from .utils import format_local


def create_app(config_name: str | None = None, overrides: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    # 1. Configuration. Overrides are used by the tests (temporary folders, keys).
    config_class = get_config(config_name)
    app.config.from_object(config_class)
    if overrides:
        app.config.update(overrides)
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=app.config["SESSION_IDLE_MINUTES"])
    # Stop here if any secret is missing or weak (fail securely).
    config_class.validate(app.config)
    os.makedirs(app.instance_path, exist_ok=True)

    configure_logging(app)

    # 2. Behind a reverse proxy, trust only the configured number of proxies
    #    for the client IP and scheme. Trusting more would let a client fake
    #    its IP address and get around rate limits.
    hops = app.config["TRUSTED_PROXY_COUNT"]
    if hops:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops, x_host=hops)

    # 3. Security extensions.
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)
    init_talisman(app)
    init_sessions(app, login_manager)

    # 4. Databases and the field encryption cipher (keys from the environment).
    db.init_app(app)
    init_cipher(app)

    # 5. Routes, error pages, command line tasks and template helpers.
    _register_blueprints(app)
    _register_template_helpers(app)

    from .cli import register_cli
    from .errors import register_error_handlers

    register_error_handlers(app)
    register_cli(app)

    app.logger.info("Application started with %s", config_class.__name__)
    return app


def _register_blueprints(app: Flask) -> None:
    from .blueprints.account import bp as account_bp
    from .blueprints.auth import bp as auth_bp
    from .blueprints.main import bp as main_bp
    from .blueprints.admin import bp as admin_bp
    from .blueprints.staff import bp as staff_bp
    from .blueprints.student import bp as student_bp

    for blueprint in (main_bp, auth_bp, account_bp, student_bp, staff_bp, admin_bp):
        app.register_blueprint(blueprint)


def _register_template_helpers(app: Flask) -> None:
    tz_name = app.config["DISPLAY_TIMEZONE"]

    @app.template_filter("localtime")
    def localtime_filter(value, with_time=True):
        return format_local(value, tz_name, with_time)

    @app.context_processor
    def inject_globals():
        return {
            "app_name": app.config["APP_NAME"],
            "service_name": app.config["SERVICE_NAME"],
            "csrf_field": csrf_field,
        }


def csrf_field():
    """Hidden CSRF input for a form. Used instead of form.hidden_tag() so a
    page with several forms does not repeat the same HTML id."""
    return Markup('<input type="hidden" name="csrf_token" value="{}">').format(generate_csrf())
