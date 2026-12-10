"""Google OpenID Connect ("Sign in with Google") integration."""

from authlib.integrations.flask_client import OAuth  # type: ignore[import-untyped]
from api.settings import get_setting

from api.sys_config import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
)

GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"
# Only verified Google emails from these domains may sign in.
ALLOWED_EMAIL_DOMAINS = str(get_setting("LOGIN_DOMAINS")).split(',')
oauth = OAuth()
# Only verified Google emails from these domains may sign in.

def init_oauth(app) -> OAuth:
    """Attach the OAuth client to the Flask app."""
    oauth.init_app(app)
    oauth.register(
        name="google",
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        server_metadata_url=GOOGLE_DISCOVERY_URL,
        client_kwargs={"scope": "openid email profile"},
    )
    if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
        app.logger.warning(
            "GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET are not set; "
            "Google sign-in will not work.")
    return oauth


def is_allowed_email(email: str) -> bool:
    """Return True when the email's domain is in ALLOWED_EMAIL_DOMAINS."""
    if not email or "@" not in email:
        return False
    domain = email.rsplit("@", 1)[1].strip().lower()
    return domain in ALLOWED_EMAIL_DOMAINS
