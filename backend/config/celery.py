"""Celery application. Tasks must be idempotent and receive IDs only (no PII)."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("ustozjon")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
