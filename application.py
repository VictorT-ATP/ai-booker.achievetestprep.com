import mimetypes
import os
from logging.config import dictConfig
import logging

from dotenv import load_dotenv

# Load .env before importing modules that read environment variables at import time
load_dotenv()

from flask import Flask, request, redirect, url_for
from flask_login import LoginManager, current_user  # type: ignore[import-untyped]

from api.urls import api_bp
from portal.urls import portal_bp
from portal.auth import init_oauth
from api.sys_config import ALLOWED_HOSTS, FLASK_SECRET_KEY
from security import Base, engine, get_user_by_id

mimetypes.add_type("text/javascript", ".js")

dictConfig(
    {
        "version": 1,
        "formatters": {
            "default": {
                "format": "[%(asctime)s] %(levelname)s > %(module)s: %(message)s",
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "default",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "filename": "log/app.log",
                "maxBytes": 1000000,
                "backupCount": 10,
                "formatter": "default",
            },
        },
        "root": {"level": "DEBUG", "handlers": ["console", "file"]},
    }
)

app = Flask(__name__, template_folder="portal/templates")

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.login_view = "portal.login"  # Redirects unauthorized users here
login_manager.init_app(app)

# Urls Registration
app.register_blueprint(api_bp)
app.register_blueprint(portal_bp)
app.jinja_env.variable_start_string = "[["
app.jinja_env.variable_end_string = "]]"


@login_manager.user_loader
def load_user(user_id):
    """Rebuild current_user from the session cookie on every request."""
    try:
        return get_user_by_id(int(user_id))
    except (TypeError, ValueError):
        return None


@app.before_request
def access_validation():
    public_endpoints = {
        "portal.login",
        "portal.google_login",
        "portal.google_callback",
        "static",
    }
    if request.endpoint in public_endpoints:
        return None  # Allow the request to pass through normally
    if not current_user.is_authenticated:
        return redirect(url_for("portal.login"))
    return None


def configure_app(flask_app=None):
    """Configure the Flask app (safe to call multiple times).

    This does not touch the database so it can run at import time.
    """
    flask_app = flask_app or app
    # Sessions must be signed; login_user() cannot write a session without this.
    if not flask_app.secret_key:
        flask_app.secret_key = FLASK_SECRET_KEY or os.getenv("SECRET_KEY")
    if not flask_app.secret_key:
        flask_app.logger.warning(
            "FLASK_SECRET_KEY is not set; using an insecure development key."
        )
        flask_app.secret_key = "dev-only-insecure-secret-key"

    # Google sign-in (OpenID Connect). Must run for both `python application.py`
    # and `flask --app application:app run` (the latter imports this module but
    # does not call create_app() by itself).
    init_oauth(flask_app)
    flask_app.logger.setLevel(
        logging.DEBUG
        if os.getenv("FLASK_DEBUG", "true").lower() == "true"
        else logging.INFO
    )
    flask_app.config["ALLOWED_HOSTS"] = ALLOWED_HOSTS
    return flask_app


def create_app():
    """Configure and return the module-level Flask app.

    Safe to call multiple times (tests call it after patching config).
    """
    configure_app(app)
    with app.app_context():
        # This scans your models and creates the "users" table if it doesn't exist
        Base.metadata.create_all(engine)
    return app


# Initialize OAuth/config for module-level app usage (e.g. `flask --app application:app run`).
# configure_app(app)
create_app()


if __name__ == "__main__":
    create_app().run(port=5000, debug=True)
