import MySQLdb

from api.constants import DB_CONFIG
from flask import current_app

def get_db_connector():
    try:
        conn = MySQLdb.connect(**DB_CONFIG)
    except Exception as e:
        with current_app.app_context():
            current_app.logger.error("Error connecting to stats database:", e)
    return conn

def get_scalar(query):
    with get_db_connector() as conn:
        cursor = conn.cursor()
        cursor.execute(query)
        row = cursor.fetchone()
        return row[0] if row else None

def get_select(query):
    with get_db_connector() as conn:
        cursor = conn.cursor()
        cursor.execute(query)
        return cursor.fetchall()