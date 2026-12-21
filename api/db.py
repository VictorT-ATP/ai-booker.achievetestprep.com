import MySQLdb

from api.sys_config import DB_CONFIG
from flask import current_app


def get_db_connector():
    try:
        conn = MySQLdb.connect(**DB_CONFIG)
    except Exception as e:
        with current_app.app_context():
            current_app.logger.error("Error connecting to stats database:", e)
    return conn
