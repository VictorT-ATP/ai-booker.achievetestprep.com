from contextlib import closing
import time
from functools import lru_cache

from flask import current_app, json

from api.db import get_db_connector


class ConfigurationError(Exception):
    """Raised when a required configuration entry is missing or invalid."""

    pass


_TTL = 30  # seconds
_cache = {}  # key -> (value, expires_at)


def get_setting(key):
    now = time.monotonic()
    hit = _cache.get(key)
    if hit and hit[1] > now:
        return hit[0]

    value = _fetch_setting(key)  # your existing query
    _cache[key] = (value, now + _TTL)
    return value


def set_setting(key, value):
    ok = _write_setting_to_db(key, value)
    if ok:
        _cache.pop(key, None)


def _fetch_setting(key):
    result = None
    with closing(get_db_connector()) as conn:
        if conn is None:
            return
        get_query = "select value from settings where id = %s"
        cursor = None
        try:
            with conn.cursor() as cursor:
                cursor.execute(get_query, (key,))
                record_returned = cursor.fetchone()
                if record_returned:
                    result = record_returned[0]
        except Exception as ex:
            with current_app.app_context():
                current_app.logger.error(ex)
    return result


def _write_setting_to_db(key, value):
    success = False
    if isinstance(value, dict):
        value = json.dumps(value)
    with get_db_connector() as conn:
        if conn is None:
            return success
        try:
            cursor = conn.cursor()
            query = "insert into settings (id, value) values (%s, %s) on duplicate key update value = %s"
            cursor.execute(query, (key, value, value))
            conn.commit()
            success = True
        except Exception as ex:
            with current_app.app_context():
                current_app.logger.error(ex)
        if cursor:
            cursor.close()
        if conn:
            conn.close()
    return success
