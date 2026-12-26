import threading
import time
import unittest
from unittest.mock import patch

from service import worker


class WorkerTest(unittest.TestCase):
    def setUp(self):
        # Reset singleton state between tests.
        worker.stop(timeout=1)
        deadline = time.time() + 2
        while time.time() < deadline:
            with worker._lock:
                t = worker._thread
            if t is None or not t.is_alive():
                break
            time.sleep(0.01)
        with worker._lock:
            worker._thread = None
            worker._stop_event.clear()
            worker._run_token = None
            worker._status.update(
                {
                    "running": False,
                    "stopping": False,
                    "started_at": None,
                    "last_run_at": None,
                    "last_success_at": None,
                    "last_error": None,
                    "runs": 0,
                    "next_run_at": None,
                    "interval_minutes": worker.DEFAULT_INTERVAL_MINUTES,
                    "window_start": None,
                    "window_end": None,
                    "message": "not started",
                }
            )

    def tearDown(self):
        worker.stop(timeout=1)

    def test_start_is_singleton_and_status_reports_running(self):
        started = threading.Event()
        release = threading.Event()

        def fake_batch():
            started.set()
            release.wait(timeout=2)
            return {"processed": 0}

        with patch.object(worker, "process_lead_batch", side_effect=fake_batch), patch.object(
            worker, "get_dialer_window_config", return_value=(worker._parse_time("00:00","00:00"), worker._parse_time("23:59:59","23:59:59"))
        ), patch.object(worker, "_in_active_window", return_value=True), patch.object(worker, "persist_external_state"):
            first = worker.start(interval_minutes=15, window_start="00:00", window_end="23:59:59")
            self.assertTrue(first["running"])
            self.assertTrue(started.wait(timeout=2))
            second = worker.start(interval_minutes=15, window_start="00:00", window_end="23:59:59")
            self.assertEqual(second["message"], "already running")

            with worker._lock:
                self.assertIsNotNone(worker._thread)
                self.assertTrue(worker._thread.is_alive())

            st = worker.status()
            self.assertTrue(st["running"])
            self.assertEqual(st["interval_minutes"], 15)
            self.assertEqual(st["window_start"], "00:00:00")
            self.assertEqual(st["window_end"], "23:59:59")

            release.set()
            stop = worker.stop(timeout=1)
            self.assertIn(stop["message"], ("stopping", "stopped", "not running"))

        deadline = time.time() + 2
        while time.time() < deadline:
            if not worker.is_running():
                break
            time.sleep(0.01)
        self.assertFalse(worker.is_running())

    def test_stop_is_idempotent(self):
        st = worker.stop()
        self.assertFalse(st["running"])
        st2 = worker.stop()
        self.assertFalse(st2["running"])
        self.assertEqual(st2["message"], "not running")

    def test_loop_handles_exception_and_keeps_running(self):
        calls = {"n": 0}

        def flaky_batch():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("boom")
            return {"processed": 1}

        with patch.object(worker, "process_lead_batch", side_effect=flaky_batch), patch.object(
            worker, "get_dialer_window_config", return_value=(worker._parse_time("00:00","00:00"), worker._parse_time("23:59:59","23:59:59"))
        ), patch.object(worker, "_in_active_window", return_value=True), patch.object(worker, "persist_external_state"), patch.object(
            worker, "_wait_interruptible", side_effect=[False, True]
        ):
            worker.start(interval_minutes=1, window_start="00:00", window_end="23:59:59")
            deadline = time.time() + 2
            while time.time() < deadline:
                with worker._lock:
                    runs = worker._status["runs"]
                    err = worker._status["last_error"]
                if runs >= 1:
                    break
                time.sleep(0.01)
            # allow stop path to settle
            worker.stop(timeout=1)
            self.assertGreaterEqual(calls["n"], 2)
            self.assertIsNone(worker.status()["last_error"])


if __name__ == "__main__":
    unittest.main()
