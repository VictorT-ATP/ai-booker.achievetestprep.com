"""Singleton background worker for batch lead dialing.

Runs in the gRPC backend process. Control methods are non-blocking and safe to
call from RPC handlers. The worker loop never calls GetStatus or other RPCs.
"""

from __future__ import annotations

import logging
import os
import threading
import time
import uuid
from datetime import datetime, time as dt_time, timedelta
from typing import Any

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_thread: threading.Thread | None = None
_stop_event = threading.Event()
_run_token: str | None = None

DEFAULT_INTERVAL_MINUTES = 15
DEFAULT_WINDOW_START = dt_time(8, 0)   # local server time
DEFAULT_WINDOW_END = dt_time(0, 0)      # local server time; 00:00 means midnight/end-of-day window
MIN_INTERVAL_SECONDS = 5
STOP_POLL_SECONDS = 1.0
ERROR_BACKOFF_SECONDS = 30

_status: dict[str, Any] = {
    "running": False,
    "stopping": False,
    "started_at": None,
    "last_run_at": None,
    "last_success_at": None,
    "last_error": None,
    "runs": 0,
    "next_run_at": None,
    "interval_minutes": DEFAULT_INTERVAL_MINUTES,
    "window_start": None,
    "window_end": None,
    "message": "not started",
}


def _now() -> datetime:
    return datetime.now()


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat(timespec="seconds") if dt else None


def _snapshot() -> dict[str, Any]:
    with _lock:
        return dict(_status)


def status() -> dict[str, Any]:
    """Return current in-memory worker status. Non-blocking, no RPC/DB calls."""
    return _snapshot()


def is_running() -> bool:
    with _lock:
        return _thread is not None and _thread.is_alive() and bool(_status.get("running"))


def _parse_time(value: Any, default: dt_time) -> dt_time:
    """Parse a time from HH:MM[:SS], ISO datetime, or datetime/time.

    Returns `default` for missing/invalid values. This is intentionally permissive
    because the config source will be wired later.
    """
    if value is None or value == "":
        return default
    if isinstance(value, datetime):
        return value.time().replace(microsecond=0)
    if isinstance(value, dt_time):
        return value.replace(microsecond=0)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return default
        for fmt in ("%H:%M", "%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(text, fmt).time().replace(microsecond=0)
            except ValueError:
                continue
        try:
            # ISO datetime with timezone/offset etc.
            return datetime.fromisoformat(text).time().replace(microsecond=0)
        except ValueError:
            logger.warning("Invalid dialer window time %r; using default %s", value, default)
            return default
    logger.warning("Unsupported dialer window time type %s; using default %s", type(value), default)
    return default


def get_dialer_window_config() -> tuple[dt_time, dt_time]:
    """Load configured dialer window (start/end).

    Placeholder/default implementation:
    - Uses env vars DIALER_WINDOW_START / DIALER_WINDOW_END when present.
    - Otherwise falls back to defaults.

    The real DB-backed config (start/end datetimes) should be wired here later.
    Do not add MySQL references outside this hook.
    """
    start = _parse_time(os.getenv("DIALER_WINDOW_START"), DEFAULT_WINDOW_START)
    end = _parse_time(os.getenv("DIALER_WINDOW_END"), DEFAULT_WINDOW_END)
    return start, end


def _seconds_until_window_start(now: datetime, window_start: dt_time) -> int:
    start_today = now.replace(
        hour=window_start.hour,
        minute=window_start.minute,
        second=window_start.second,
        microsecond=0,
    )
    if now < start_today:
        target = start_today
    else:
        target = start_today + timedelta(days=1)
    return max(1, int((target - now).total_seconds()))


def _in_active_window(now: datetime, window_start: dt_time, window_end: dt_time) -> bool:
    """Return True when `now` is inside the daily window.

    - start == end means always active.
    - end < start means window crosses midnight (e.g. 20:00 -> 06:00).
    - end > start means same-day window (e.g. 08:00 -> 00:00 handled by caller as 00:00 next day semantics is not assumed).
    """
    if window_start == window_end:
        return True

    start_dt = now.replace(
        hour=window_start.hour, minute=window_start.minute, second=window_start.second, microsecond=0
    )
    end_dt = now.replace(
        hour=window_end.hour, minute=window_end.minute, second=window_end.second, microsecond=0
    )

    if window_start < window_end:
        return start_dt <= now < end_dt

    # Cross-midnight window (start > end): active after start or before end.
    return now >= start_dt or now < end_dt


def _next_window_start(now: datetime, window_start: dt_time) -> datetime:
    start_today = now.replace(
        hour=window_start.hour, minute=window_start.minute, second=window_start.second, microsecond=0
    )
    if now < start_today:
        return start_today
    return start_today + timedelta(days=1)


def process_lead_batch() -> dict[str, Any]:
    """Placeholder for batch lead processing.

    The real implementation will be provided later. It must not call GetStatus or
    other service RPCs.
    """
    logger.info("Batch lead check tick (placeholder): no-op")
    return {"processed": 0, "status": "noop"}


def persist_external_state(payload: dict[str, Any]) -> None:
    """Placeholder hook for external MySQL persistence.

    Intentionally left unimplemented to avoid changing existing MySQL references.
    """
    # TODO: wire to external MySQL update when schema/config are provided.
    logger.debug("persist_external_state placeholder payload=%s", payload)


def _set_status(**updates: Any) -> None:
    with _lock:
        _status.update(updates)


def start(
    interval_minutes: int | None = DEFAULT_INTERVAL_MINUTES,
    window_start: Any = None,
    window_end: Any = None,
) -> dict[str, Any]:
    """Start the singleton worker thread. Returns immediately."""
    global _thread, _run_token

    interval_minutes = max(1, int(interval_minutes or DEFAULT_INTERVAL_MINUTES))
    cfg_start, cfg_end = get_dialer_window_config()
    start_time = _parse_time(window_start, cfg_start)
    end_time = _parse_time(window_end, cfg_end)

    with _lock:
        if _thread is not None and _thread.is_alive():
            _status["message"] = "already running"
            return dict(_status)

        _stop_event.clear()
        _run_token = uuid.uuid4().hex
        token = _run_token
        _status.update(
            {
                "running": True,
                "stopping": False,
                "started_at": _iso(_now()),
                "last_error": None,
                "message": "started",
                "interval_minutes": interval_minutes,
                "window_start": start_time.strftime("%H:%M:%S"),
                "window_end": end_time.strftime("%H:%M:%S"),
            }
        )
        _thread = threading.Thread(
            target=_run_loop,
            kwargs={
                "interval_minutes": interval_minutes,
                "window_start": start_time,
                "window_end": end_time,
                "run_token": token,
            },
            name="dialer-batch-worker",
            daemon=True,
        )
        _thread.start()
        return dict(_status)


def stop(timeout: float | None = None) -> dict[str, Any]:
    """Request worker stop. Returns immediately (non-blocking)."""
    global _thread
    with _lock:
        thread = _thread
        if thread is None or not thread.is_alive():
            _status.update({"running": False, "stopping": False, "message": "not running"})
            _thread = None
            return dict(_status)
        _status.update({"stopping": True, "message": "stopping"})
        _stop_event.set()

    # Optional bounded wait for callers that explicitly want it (not used by RPC handlers).
    if timeout is not None and timeout > 0:
        thread.join(timeout=min(timeout, 5.0))
        with _lock:
            if _thread is not None and not _thread.is_alive():
                _thread = None
                _status.update({"running": False, "stopping": False, "message": "stopped"})
    return _snapshot()


def _wait_interruptible(seconds: float) -> bool:
    """Wait up to seconds, returning True if stop was requested."""
    end = time.monotonic() + max(0.0, seconds)
    while not _stop_event.is_set():
        remaining = end - time.monotonic()
        if remaining <= 0:
            return False
        _stop_event.wait(timeout=min(STOP_POLL_SECONDS, remaining))
    return True


def _run_loop(
    *,
    interval_minutes: int,
    window_start: dt_time,
    window_end: dt_time,
    run_token: str,
) -> None:
    logger.info(
        "Dialer batch worker started (interval=%s min, window=%s-%s)",
        interval_minutes,
        window_start.strftime("%H:%M:%S"),
        window_end.strftime("%H:%M:%S"),
    )
    interval_seconds = max(MIN_INTERVAL_SECONDS, interval_minutes * 60)
    try:
        while not _stop_event.is_set():
            # Re-read config each cycle so DB/env changes take effect without restart.
            # get_dialer_window_config() is the hook to wire to DB config later.
            configured_start, configured_end = get_dialer_window_config()
            window_start = configured_start
            window_end = configured_end
            now = _now()
            if not _in_active_window(now, window_start, window_end):
                next_run = _next_window_start(now, window_start)
                wait_seconds = max(1, int((next_run - now).total_seconds()))
                _set_status(
                    next_run_at=_iso(next_run),
                    message="outside active window; sleeping until window start",
                    window_start=window_start.strftime("%H:%M:%S"),
                    window_end=window_end.strftime("%H:%M:%S"),
                )
                if _wait_interruptible(wait_seconds):
                    break
                continue

            run_started = _now()
            _set_status(
                last_run_at=_iso(run_started),
                message="running batch",
                window_start=window_start.strftime("%H:%M:%S"),
                window_end=window_end.strftime("%H:%M:%S"),
            )
            payload: dict[str, Any] = {
                "event": "batch_run",
                "started_at": _iso(run_started),
                "interval_minutes": interval_minutes,
                "window_start": window_start.strftime("%H:%M:%S"),
                "window_end": window_end.strftime("%H:%M:%S"),
            }
            try:
                result = process_lead_batch()
                finished = _now()
                payload.update({"status": "ok", "finished_at": _iso(finished), "result": result})
                persist_external_state(payload)
                next_run = finished + timedelta(seconds=interval_seconds)
                with _lock:
                    _status["last_success_at"] = _iso(finished)
                    _status["last_error"] = None
                    _status["runs"] = int(_status.get("runs", 0)) + 1
                    _status["next_run_at"] = _iso(next_run)
                    _status["message"] = "idle" 
            except Exception as ex:  # noqa: BLE001
                finished = _now()
                logger.exception("Dialer batch worker iteration failed")
                payload.update(
                    {
                        "status": "error",
                        "finished_at": _iso(finished),
                        "error": str(ex),
                    }
                )
                try:
                    persist_external_state(payload)
                except Exception:
                    logger.exception("persist_external_state failed after worker error")
                next_run = finished + timedelta(seconds=min(ERROR_BACKOFF_SECONDS, interval_seconds))
                _set_status(last_error=str(ex), next_run_at=_iso(next_run), message="error; backing off")
                if _wait_interruptible(min(ERROR_BACKOFF_SECONDS, interval_seconds)):
                    break
                continue

            if _wait_interruptible(interval_seconds):
                break
    finally:
        with _lock:
            global _thread, _run_token
            if _run_token == run_token:
                _status.update({"running": False, "stopping": False, "next_run_at": None, "message": "stopped"})
                _thread = None
                _run_token = None
        logger.info("Dialer batch worker stopped")
