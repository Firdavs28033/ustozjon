"""Base settings shared by every environment.

All secrets and environment-specific values come from environment variables. Nothing secret is committed.
"""

import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name: str, default: str | None = None, *, required: bool = False) -> str:
    value = os.environ.get(name, default)
    if required and not value:
        raise ImproperlyConfigured(f"Environment variable {name} is required")
    return value or ""


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


# ENVIRONMENT is one of: development, test, production. Mock providers are refused in production.
ENVIRONMENT = env("ENVIRONMENT", "development")

SECRET_KEY = env("DJANGO_SECRET_KEY", required=True)
DEBUG = False
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "rest_framework",
    "drf_spectacular",
    "ustozjon.core",
    "ustozjon.platform",
    "ustozjon.geo",
    "ustozjon.identity",
    "ustozjon.notifications",
    "ustozjon.cms",
]

MIDDLEWARE = [
    "ustozjon.core.middleware.RequestIdMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "ustozjon.core.middleware.SecurityHeadersMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "ustozjon.identity.middleware.UserLocaleMiddleware",
    "ustozjon.identity.middleware.SessionTrackingMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    }
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "ustozjon"),
        "USER": env("POSTGRES_USER", "ustozjon"),
        "PASSWORD": env("POSTGRES_PASSWORD", ""),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 60,
        "ATOMIC_REQUESTS": False,
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REDIS_URL = env("REDIS_URL", "redis://localhost:6379/0")
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}

AUTH_USER_MODEL = "identity.User"
AUTHENTICATION_BACKENDS = ["ustozjon.identity.backends.UstozjonBackend"]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Sessions: cookie-based, HttpOnly, SameSite=Lax (ADR-0005). Rotated on login by django.contrib.auth.login.
SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
SESSION_COOKIE_NAME = "uz_session"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = int(timedelta(days=14).total_seconds())
CSRF_COOKIE_NAME = "uz_csrftoken"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False  # The SPA reads it to send X-CSRFToken; it is not a secret.

# Localization: Uzbek (Latin) is the default; Russian is the second language.
LANGUAGE_CODE = "uz"
LANGUAGES = [("uz", "O‘zbekcha"), ("ru", "Русский")]
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_I18N = True
TIME_ZONE = "UTC"
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Private media storage (OD-29, docs/research/OBJECT_STORAGE_EVALUATION.md). No public URL: files are served only by
# authorized API endpoints. Swap the backend (e.g. an S3 store) via MEDIA_STORAGE_BACKEND when approved.
MEDIA_PRIVATE_ROOT = env("MEDIA_PRIVATE_ROOT", str(BASE_DIR / "var" / "media"))
STORAGES = {
    "default": {
        "BACKEND": env("MEDIA_STORAGE_BACKEND", "django.core.files.storage.FileSystemStorage"),
        "OPTIONS": {"location": MEDIA_PRIVATE_ROOT, "base_url": None},
    },
    "media": {
        "BACKEND": env("MEDIA_STORAGE_BACKEND", "django.core.files.storage.FileSystemStorage"),
        "OPTIONS": {"location": MEDIA_PRIVATE_ROOT, "base_url": None},
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_IMAGE_MAX_BYTES = 5 * 1024 * 1024
MEDIA_IMAGE_MAX_PIXELS = 25_000_000
# Upload size guard before Django buffers a request body.
DATA_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    # Default deny: every view must declare its own permission classes explicitly.
    "DEFAULT_PERMISSION_CLASSES": ["ustozjon.core.permissions.DenyAll"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_PAGINATION_CLASS": "ustozjon.core.pagination.DefaultPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "ustozjon.core.errors.problem_details_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": "300/min",
        "auth_ip": "20/min",
        # Overridable for local E2E runs only (many registrations from one IP); keep defaults elsewhere.
        "otp_request_ip": env("THROTTLE_OTP_REQUEST_IP", "10/hour"),
        "otp_request_phone": "5/hour",
        "otp_verify": "30/hour",
        "student_login_ip": "30/min",
        "guardian_invite_user": "10/day",
        "auth_start_ip": env("THROTTLE_AUTH_START_IP", "20/hour"),
        "auth_email_subject": "5/hour",
        "auth_verify_ip": "60/hour",
        "telegram_webhook": "600/min",
        "data_request_user": "10/hour",
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Ustozjon API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "OAS_VERSION": "3.1.0",
    "COMPONENT_SPLIT_REQUEST": True,
}

# Celery
CELERY_BROKER_URL = env("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = None
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 240
CELERY_BEAT_SCHEDULE = {
    "dispatch-outbox": {"task": "ustozjon.core.tasks.dispatch_outbox", "schedule": 5.0},
    "process-data-requests": {"task": "ustozjon.identity.tasks.process_due_data_requests", "schedule": 60.0},
}

# Email (dev: Mailpit; prod: configured later, OD-07)
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST", "localhost")
EMAIL_PORT = int(env("EMAIL_PORT", "1025"))
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "no-reply@ustozjon.local")

# Provider adapters (ADR-0007). Mock providers are refused when ENVIRONMENT=production.
SMS_PROVIDER = env("SMS_PROVIDER", "ustozjon.identity.providers.MockSmsProvider")
EMAIL_OTP_PROVIDER = env("EMAIL_OTP_PROVIDER", "ustozjon.identity.providers.DjangoEmailProvider")
TELEGRAM_PROVIDER = env("TELEGRAM_PROVIDER", "ustozjon.identity.telegram.providers.MockTelegramProvider")
# Telegram bot (ADR-0012). The token and webhook secret live only in server-side environment variables.
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME", "UstozjonDevBot")
TELEGRAM_WEBHOOK_SECRET = env("TELEGRAM_WEBHOOK_SECRET", "")  # empty: webhook endpoint disabled (404)

# Application-level encryption key for secrets at rest (TOTP secrets). Fernet key, base64.
FIELD_ENCRYPTION_KEY = env("FIELD_ENCRYPTION_KEY", required=True)
# Key ring for authenticated encryption of personal-data exports (identity/export_crypto.py, F-05):
# "<key id>:<secret>[,<key id>:<secret>...]", first entry encrypts. Server environment only; never in git or the DB.
DATA_EXPORT_KEYS = env("DATA_EXPORT_KEYS", required=True)
# Salt for hashing IPs and user agents in audit and consent records.
AUDIT_HASH_SALT = env("AUDIT_HASH_SALT", required=True)

# Auth policy (SECURITY T2/T3)
OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5
AUTH_CHALLENGE_TTL_SECONDS = 300  # passwordless challenges: at most five minutes
AUTH_CODE_RESEND_SECONDS = 60
AUTH_RECENT_SECONDS = 10 * 60  # "recent sign-in" window for adding/removing login methods and data requests
STUDENT_PIN_MAX_FAILURES = 5
STUDENT_PIN_LOCKOUT_SECONDS = 15 * 60
STAFF_SESSION_IDLE_SECONDS = 30 * 60
INVITE_TTL_HOURS = 72
DELETION_GRACE_DAYS = 14  # CHILD_SAFETY §3: grace period to export before deletion
DATA_EXPORT_TTL_DAYS = 7
MAX_GUARDIANS_PER_CHILD = 4
# Public origins used to build links in invitation messages.
FRONTEND_ORIGIN = env("FRONTEND_ORIGIN", "http://localhost:3000")
STUDIO_ORIGIN = env("STUDIO_ORIGIN", "http://localhost:3001")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "ustozjon.core.logging.RequestIdFilter"},
        "scrub_pii": {"()": "ustozjon.core.logging.PiiScrubbingFilter"},
    },
    "formatters": {"json": {"()": "ustozjon.core.logging.JsonFormatter"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            "filters": ["request_id", "scrub_pii"],
        }
    },
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
