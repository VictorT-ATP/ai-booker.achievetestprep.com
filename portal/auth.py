"""Google OpenID Connect ("Sign in with Google") integration."""

import logging

from authlib.integrations.flask_client import OAuth  # type: ignore[import-untyped]
from api.settings import get_setting

from api.sys_config import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
)

GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"

logger = logging.getLogger(__name__)


def _load_allowed_login_domains() -> list[str]:
    """Load allowed sign-in domains from settings (comma-separated)."""
    try:
        login_domains_settings = get_setting("LOGIN_DOMAINS")
    except Exception:
        # Import-time/config-load failures (e.g. no app context/DB) should not
        # prevent the module from loading; enforce no domains until configured.
        logger.warning(
            "Could not load LOGIN_DOMAINS setting; defaulting to no allowed domains."
        )
        return []
    if login_domains_settings is None:
        return []
    return [
        d.strip().lower() for d in str(login_domains_settings).split(",") if d.strip()
    ]


# Only verified Google emails from these domains may sign in.
ALLOWED_LOGIN_DOMAINS = _load_allowed_login_domains()
# Backward-compatible alias (older tests/code used this name).
ALLOWED_EMAIL_DOMAINS = ALLOWED_LOGIN_DOMAINS

oauth = OAuth()
# Register at import time so `oauth.google` exists even when the app is served
# as the module-level Flask object (e.g. `flask --app application:app run`).
# init_oauth() still binds the client to the specific Flask app instance.
oauth.register(
    name="google",
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url=GOOGLE_DISCOVERY_URL,
    client_kwargs={"scope": "openid email profile"},
)


def init_oauth(app) -> OAuth:
    """Attach the OAuth client to the Flask app."""
    oauth.init_app(app)
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        app.logger.warning(
            "GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET are not set; "
            "Google sign-in will not work."
        )
    return oauth


def is_allowed_email(email: str) -> bool:
    """Return True when the email's domain is in ALLOWED_EMAIL_DOMAINS."""
    if not email or "@" not in email:
        return False
    domain = email.rsplit("@", 1)[1].strip().lower()
    # Support both names (tests/config may set either).
    allowed = ALLOWED_EMAIL_DOMAINS or ALLOWED_LOGIN_DOMAINS
    return domain in [d.strip().lower() for d in allowed]
