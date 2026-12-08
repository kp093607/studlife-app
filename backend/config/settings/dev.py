"""Development settings for STUDLIFE."""
from .base import *  # noqa: F401, F403

DEBUG = True

if not ALLOWED_HOSTS:
    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
    "anon": "1000/hour",
    "user": "5000/hour",
    "auth": "100/hour",
    "ai": "200/hour",
}
