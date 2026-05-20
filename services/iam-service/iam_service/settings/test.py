"""Settings test — SQLite in-memory, cache LocMem, MD5 hasher (suite rápida).

iam-service no depende de features SQL específicas de PostgreSQL en B3, así
que SQLite alcanza para validar el flujo de auth/refresh/logout/JWKS sin
necesidad de un Postgres local arrancado.
"""

from .base import *  # noqa: F401, F403

DEBUG = False
ENVIRONMENT = "test"
SECRET_KEY = "test-secret"  # noqa: S105

DATABASES = {  # noqa: F811
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

CACHES = {  # noqa: F811
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test",
    }
}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

ALLOWED_HOSTS = ["*"]

# Quitamos los rate limits en tests — interfieren con loops de fixtures.
REST_FRAMEWORK = {  # noqa: F811
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_THROTTLE_RATES": {
        "login": "1000/min",
        "refresh": "1000/min",
    },
}

LOGGING = {  # noqa: F811
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"null": {"class": "logging.NullHandler"}},
    "root": {"handlers": ["null"], "level": "CRITICAL"},
}
