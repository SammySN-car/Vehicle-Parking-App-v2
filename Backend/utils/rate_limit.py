import threading
import time


class FailureThrottle:
    """Counts failed attempts per key inside a sliding window.

    In-process only: enough to slow password guessing against a single API
    process without adding a dependency. Use Redis if the API is scaled out.
    """

    def __init__(self, max_failures, window_seconds):
        self.max_failures = max_failures
        self.window = window_seconds
        self._failures = {}
        self._lock = threading.Lock()

    def _recent(self, key, now):
        stamps = [t for t in self._failures.get(key, ()) if now - t < self.window]
        if stamps:
            self._failures[key] = stamps
        else:
            self._failures.pop(key, None)
        return stamps

    def retry_after(self, key):
        """Seconds until key may try again, or 0 when it is not blocked."""
        now = time.monotonic()
        with self._lock:
            stamps = self._recent(key, now)
            if len(stamps) < self.max_failures:
                return 0
            return max(1, int(self.window - (now - stamps[0])) + 1)

    def fail(self, key):
        with self._lock:
            self._failures.setdefault(key, []).append(time.monotonic())

    def reset(self, key=None):
        with self._lock:
            if key is None:
                self._failures.clear()
            else:
                self._failures.pop(key, None)
