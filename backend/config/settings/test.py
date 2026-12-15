"""Settings for the automated test suite. Uses synthetic data only."""

import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-insecure-key-not-for-production")
os.environ.setdefault("FIELD_ENCRYPTION_KEY", "3q0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")  # test-only key
os.environ.setdefault("AUDIT_HASH_SALT", "test-only-salt")
os.environ.setdefault("MEDIA_PRIVATE_ROOT", __import__("tempfile").mkdtemp(prefix="ustozjon-test-media-"))
os.environ.setdefault("DATA_EXPORT_KEYS", "t1:test-only-data-export-secret-not-for-production")

from .base import *  # noqa: E402, F403
from .base import REST_FRAMEWORK  # noqa: E402

ENVIRONMENT = "test"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # speed; tests only
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
SESSION_ENGINE = "django.contrib.sessions.backends.db"
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CELERY_TASK_ALWAYS_EAGER = True
REST_FRAMEWORK = {**REST_FRAMEWORK}
LOGGING = {"version": 1, "disable_existing_loggers": False}
