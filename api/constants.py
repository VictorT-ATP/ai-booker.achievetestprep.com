import os
SERVICE_URL = os.getenv('SERVICE_URL', 'http://localhost:8080')
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS","")
DB_CONFIG = {
    "host": os.getenv("STATS_HOST", ""),
    "port": 3306,
    "user": os.getenv("STATS_USER", ""),
    "password": os.getenv("STATS_PWD", ""),
    "database": os.getenv("STATS_DB", "")
}
