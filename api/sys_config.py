import os

SERVICE_URL = os.getenv("SERVICE_URL", "http://localhost:8080")
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "")
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "")
DB_CONFIG: dict[str, str | int] = {
    "host": os.getenv("STATS_HOST", ""),
    "port": 3306,
    "user": os.getenv("STATS_USER", ""),
    "password": os.getenv("STATS_PWD", ""),
    "database": os.getenv("STATS_DB", ""),
}


def _csv_env(name: str) -> list[str]:
    """Parse a comma-separated environment variable into lowercase values."""
    return [
        value.strip().lower()
        for value in os.getenv(name, "").split(",")
        if value.strip()
    ]


# Google OpenID Connect
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
# Optional explicit redirect URI; defaults to url_for(..., _external=True).
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "")
