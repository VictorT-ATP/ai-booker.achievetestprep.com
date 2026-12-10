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
from api.sys_config import ALLOWED_HOSTS
from security import Base, engine, get_user_by_id

mimetypes.add_type('text/javascript', '.js')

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
login_manager.login_view = 'portal.login'  # Redirects unauthorized users here
login_manager.init_app(app)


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
        'portal.login',
        'portal.google_login',
        'portal.google_callback',
        'static',
    }
    if request.endpoint in public_endpoints:
        return None # Allow the request to pass through normally
    if not current_user.is_authenticated:
        return redirect(url_for('portal.login'))
    return None

def create_app():
    # Sessions must be signed; login_user() cannot write a session without this.
    app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.getenv("SECRET_KEY")
    if not app.secret_key:
        app.logger.warning(
            "FLASK_SECRET_KEY is not set; using an insecure development key.")
        app.secret_key = "dev-only-insecure-secret-key"

    # Google sign-in (OpenID Connect)
    init_oauth(app)

    # Urls Registration
    app.register_blueprint(api_bp)
    app.register_blueprint(portal_bp)
    #
    app.jinja_env.variable_start_string = '[['
    app.jinja_env.variable_end_string = ']]'
    app.logger.setLevel(logging.DEBUG if os.getenv(
        "FLASK_DEBUG", "true").lower() == "true" else logging.INFO)
    app.config['ALLOWED_HOSTS'] = ALLOWED_HOSTS
    with app.app_context():
        # This scans your models and creates the "users" table if it doesn't exist
        Base.metadata.create_all(engine)
    return app



if __name__ == "__main__":
    main_app = create_app()
    main_app.run(port=5000, debug=True)