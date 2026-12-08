"""Lightweight background task executor for non-blocking operations."""
import logging
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger("studlife.tasks")
_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="studlife-bg")


def submit_background_task(fn, *args, **kwargs):
    """Submit a non-blocking background job with safe exception logging."""
    def _runner():
        try:
            fn(*args, **kwargs)
        except Exception:
            logger.exception("Background task %s failed", getattr(fn, "__name__", str(fn)))

    return _executor.submit(_runner)
