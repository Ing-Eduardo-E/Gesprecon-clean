"""Settings base — presupuesto-service.

Multi-tenant por columna `tenant_id` (no schema-per-tenant). Cada modelo
arrastra el `tenant_id` extraído del JWT.
"""

from __future__ import annotations

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ENVIRONMENT=(str, "development"),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1", "presupuesto.gesprecon.localhost"]),
)
environ.Env.read_env(BASE_DIR / ".env")

ENVIRONMENT = env("ENVIRONMENT")
DEBUG = env("DEBUG")
SECRET_KEY = env("SECRET_KEY", default="dev-secret-no-usar-en-prod")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

ROOT_URLCONF = "presupuesto_service.urls"
WSGI_APPLICATION = "presupuesto_service.wsgi.application"
ASGI_APPLICATION = "presupuesto_service.asgi.application"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "django_filters",
    "corsheaders",
    # Apps de dominio
    "common",
    "rubros",
    "clasificadores",
    "ingresos",
    "gastos",
    "flujo",
    "modificaciones",
    "presu_outbox",
    "presu_consumer",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", default="presupuesto_service_db"),
        "USER": env("DB_USER", default="gesprecon"),
        "PASSWORD": env("DB_PASSWORD", default="dev_password_change_me"),
        "HOST": env("DB_HOST", default="localhost"),
        "PORT": env("DB_PORT", default="5432"),
        "CONN_MAX_AGE": 60,
    }
}

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": [
            "django.template.context_processors.debug",
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
        ]},
    },
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "common.authentication.RemoteJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "common.permissions.IsAuthenticatedRemote",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Gesprecon presupuesto-service API",
    "VERSION": "0.1.0",
    "DESCRIPTION": (
        "Dominio presupuestal Gesprecon — Decreto 111/1996. "
        "Rubros, Ingresos, Gastos, flujo CDP→RP→OP→PP, Modificaciones."
    ),
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api/presupuesto/",
    "TAGS": [
        {"name": "rubros", "description": "Rubros y Clasificadores presupuestales."},
        {"name": "ingresos", "description": "Presupuesto de Ingresos."},
        {"name": "gastos", "description": "Presupuesto de Gastos."},
        {"name": "flujo", "description": "CDP, RP, OP, PP."},
        {"name": "modificaciones", "description": "Adición, reducción, traslado."},
    ],
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.db.backends": {"level": "WARNING"},
    },
}

# ---------- JWT (validamos RS256 contra JWKS de iam-service) ----------
JWT_ISSUER = env("JWT_ISSUER", default="iam.gesprecon.local")
JWT_AUDIENCE = env("JWT_AUDIENCE", default="gesprecon-api")
JWKS_URL = env(
    "JWKS_URL",
    default="http://iam-service:8000/.well-known/jwks.json",
)
JWKS_CACHE_TTL_SECONDS = env.int("JWKS_CACHE_TTL_SECONDS", default=300)

# ---------- Redis (cache + streams) ----------
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/2")

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": True,
        },
        "KEY_PREFIX": "presupuesto-service",
    }
}

# ---------- Outbox ----------
OUTBOX_STREAM_MAXLEN = env.int("OUTBOX_STREAM_MAXLEN", default=10000)

# ---------- Consumer cross-servicio ----------
PRESU_CONSUMER_STREAMS: list[str] = env.list(
    "PRESU_CONSUMER_STREAMS",
    default=[
        "events.iam.tenant.updated.v1",
        "events.core.user.updated.v1",
        "events.core.user.deleted.v1",
    ],
)
PRESU_CONSUMER_BLOCK_MS = env.int("PRESU_CONSUMER_BLOCK_MS", default=5000)
PRESU_CONSUMER_BATCH = env.int("PRESU_CONSUMER_BATCH", default=50)
