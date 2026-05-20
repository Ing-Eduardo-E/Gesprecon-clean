"""Settings base de core-platform — comunes a dev / test / prod.

Multi-tenant con django-tenants (schema-per-tenant en PostgreSQL).
- SHARED_APPS viven en el schema `public`.
- TENANT_APPS viven en cada schema de empresa.
- En B1 el servicio puede levantar contra el schema `public` sin tenants creados.
"""

from __future__ import annotations

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # services/core-platform/

env = environ.Env(
    DEBUG=(bool, False),
    ENVIRONMENT=(str, "development"),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1", "core.gesprecon.localhost"]),
)
environ.Env.read_env(BASE_DIR / ".env")

# ---------- Core ----------
ENVIRONMENT = env("ENVIRONMENT")
DEBUG = env("DEBUG")
SECRET_KEY = env("SECRET_KEY", default="dev-secret-no-usar-en-prod")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

ROOT_URLCONF = "core_platform.urls"
PUBLIC_SCHEMA_URLCONF = "core_platform.urls"   # mismo URLCONF en public por ahora

WSGI_APPLICATION = "core_platform.wsgi.application"
ASGI_APPLICATION = "core_platform.asgi.application"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"   # B3 introducirá UUIDs

# ---------- django-tenants ----------
SHARED_APPS = (
    "django_tenants",          # OBLIGATORIO primero
    "tenants",                 # tenants.Empresa = TenantMixin (define los tenants)
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.admin",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "django_filters",
    "common",
    "ubicaciones",
    "catalogos",
    "core_consumer",
    "user_readmodel",
)

TENANT_APPS = (
    "django.contrib.contenttypes",
    "vigencias",
    "configuracion",
)

INSTALLED_APPS = list(SHARED_APPS) + [a for a in TENANT_APPS if a not in SHARED_APPS]

TENANT_MODEL = "tenants.Empresa"
TENANT_DOMAIN_MODEL = "tenants.EmpresaDomain"

DATABASE_ROUTERS = ("django_tenants.routers.TenantSyncRouter",)

# ---------- Database ----------
# django-tenants exige el backend postgresql_backend.
# En B1 si no hay Postgres, `python manage.py check` igualmente funciona porque
# Django no abre conexión salvo que se le pida. `runserver` SÍ necesita BD.
DATABASES = {
    "default": {
        "ENGINE": "django_tenants.postgresql_backend",
        "NAME": env("DB_NAME", default="core_platform_db"),
        "USER": env("DB_USER", default="gesprecon"),
        "PASSWORD": env("DB_PASSWORD", default="dev_password_change_me"),
        "HOST": env("DB_HOST", default="localhost"),
        "PORT": env("DB_PORT", default="5432"),
        "CONN_MAX_AGE": 60,
    }
}

# ---------- Middleware ----------
MIDDLEWARE = [
    # Guard explícito de 404 JSON para hosts desconocidos (B5).
    "core_platform.middleware.tenant_resolver.TenantResolverMiddleware",
    # Activación de schema PostgreSQL según host.
    "django_tenants.middleware.main.TenantMainMiddleware",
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

# corsheaders se añade en INSTALLED_APPS si lo necesitamos en B4. Por ahora se
# carga el middleware pero la app no es obligatoria si DEBUG y no se aplica.
INSTALLED_APPS += ["corsheaders"]

# ---------- Templates ----------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ---------- Auth ----------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------- i18n / tz ----------
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# ---------- Static / Media ----------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# ---------- DRF ----------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "core_platform.auth.jwt_validator.JWTAuthentication",
        # Mantener SessionAuthentication sólo para /admin (no para /api/).
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "core_platform.auth.permissions.IsAuthenticatedJWT",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
    ),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "core-platform API",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}

# ---------- Logging ----------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {"format": "%(levelname)s %(name)s %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.db.backends": {"level": "WARNING"},
    },
}

# ---------- JWT (B5 lo activa) ----------
JWT_ISSUER = env("JWT_ISSUER", default="iam.gesprecon.local")
JWT_AUDIENCE = env("JWT_AUDIENCE", default="gesprecon-api")
JWKS_URL = env("JWKS_URL", default="http://iam-service:8002/.well-known/jwks.json")
JWKS_CACHE_TTL_SECONDS = env.int("JWKS_CACHE_TTL_SECONDS", default=300)

# ---------- Redis (B6 lo activa) ----------
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
OUTBOX_STREAM_MAXLEN = env.int("OUTBOX_STREAM_MAXLEN", default=10000)

# ---------- Consumer cross-servicio (F3.0) ----------
# Streams emitidos por iam-service (u otros) que este servicio consume.
CORE_CONSUMER_STREAMS: list[str] = env.list(
    "CORE_CONSUMER_STREAMS",
    default=[
        "events.iam.tenant.created.v1",
        "events.iam.tenant.updated.v1",
        "events.iam.tenant.deleted.v1",
        "events.core.user.updated.v1",
        "events.core.user.deleted.v1",
    ],
)
CORE_CONSUMER_BLOCK_MS = env.int("CORE_CONSUMER_BLOCK_MS", default=5000)
CORE_CONSUMER_BATCH = env.int("CORE_CONSUMER_BATCH", default=50)

# Token compartido para endpoints internos (F3.2). Si está vacío, los
# endpoints `/api/core/tenants/internal/*` quedan deshabilitados (fail-closed).
CORE_INTERNAL_TOKEN = env("CORE_INTERNAL_TOKEN", default="")

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": True,
        },
        "KEY_PREFIX": "core-platform",
    }
}
