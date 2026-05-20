"""Settings base de iam-service — comunes a dev / test / prod.

iam-service NO usa django-tenants (es un servicio compartido para todos los
tenants). Cada usuario lleva su `tenant_id` (UUID) como columna libre; las
políticas multi-tenant se aplican en consultas/serializers, no en schemas.
"""

from __future__ import annotations

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # services/iam-service/

env = environ.Env(
    DEBUG=(bool, False),
    ENVIRONMENT=(str, "development"),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1", "iam.gesprecon.localhost"]),
)
environ.Env.read_env(BASE_DIR / ".env")

# ---------- Core ----------
ENVIRONMENT = env("ENVIRONMENT")
DEBUG = env("DEBUG")
SECRET_KEY = env("SECRET_KEY", default="dev-secret-no-usar-en-prod")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

ROOT_URLCONF = "iam_service.urls"
WSGI_APPLICATION = "iam_service.wsgi.application"
ASGI_APPLICATION = "iam_service.asgi.application"

# Todos los PKs son UUID en este servicio (ver modelos).
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------- Apps ----------
INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.admin",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "django_filters",
    "corsheaders",
    # Apps propias
    "common",
    "users",
    "roles",
    "authn",   # carpeta `authn/` para evitar colisión con django.contrib.auth
    "jwks",
    "organizations",
    "iam_outbox",
    "iam_consumer",
]

# Usuario custom — UUID PK, email como USERNAME_FIELD.
AUTH_USER_MODEL = "users.User"

# ---------- Middleware ----------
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

# ---------- Database ----------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", default="iam_service_db"),
        "USER": env("DB_USER", default="gesprecon"),
        "PASSWORD": env("DB_PASSWORD", default="dev_password_change_me"),
        "HOST": env("DB_HOST", default="localhost"),
        "PORT": env("DB_PORT", default="5432"),
        "CONN_MAX_AGE": 60,
    }
}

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
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Argon2 como hash primario (más resistente que PBKDF2 por defecto).
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]

# ---------- i18n / tz ----------
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# ---------- Static ----------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# ---------- DRF ----------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        # SessionAuthentication permite usar /admin para rotar JWKS sin JWT propio.
        # Los endpoints públicos de /auth/ desactivan auth_classes a nivel de vista.
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
    ),
    "DEFAULT_THROTTLE_CLASSES": (),
    "DEFAULT_THROTTLE_RATES": {
        "login": "5/min",
        "refresh": "20/min",
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Gesprecon iam-service API",
    "VERSION": "0.2.0",
    "DESCRIPTION": (
        "API del servicio IAM de Gesprecon. Fuente de verdad para usuarios, "
        "roles, scopes y tenants. Emite JWT RS256 que el resto del ecosistema "
        "valida contra `/.well-known/jwks.json`. Publica eventos "
        "`iam.tenant.created.v1`, `iam.tenant.updated.v1`, "
        "`iam.tenant.deleted.v1` en su outbox transaccional."
    ),
    "CONTACT": {"name": "Equipo plataforma Gesprecon"},
    "LICENSE": {"name": "Proprietary"},
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api/iam/",
    "TAGS": [
        {"name": "auth", "description": "Login, refresh, logout y rotación de JWKS."},
        {"name": "users", "description": "Gestión de usuarios + auditoría + set-password."},
        {"name": "roles", "description": "Roles, scopes y asignaciones."},
        {"name": "organizations",
         "description": "Tenants (organizaciones). Emite eventos `iam.tenant.*` al modificar."},
        {"name": "jwks", "description": "Claves públicas RS256 para validar JWT."},
    ],
    "SERVERS": [
        {"url": "http://localhost:8001", "description": "Desarrollo local"},
        {"url": "https://iam.gesprecon.local", "description": "Producción"},
    ],
    "EXTERNAL_DOCS": {
        "description": "Schemas de eventos publicados (iam.tenant.*)",
        "url": "https://github.com/gesprecon/platform/tree/main/shared/events/iam",
    },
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

# ---------- JWT (RS256) ----------
JWT_ISSUER = env("JWT_ISSUER", default="iam.gesprecon.local")
JWT_AUDIENCE = env("JWT_AUDIENCE", default="gesprecon-api")
JWT_ACCESS_TTL_SECONDS = env.int("JWT_ACCESS_TTL_SECONDS", default=15 * 60)        # 15 min
JWT_REFRESH_TTL_SECONDS = env.int("JWT_REFRESH_TTL_SECONDS", default=7 * 24 * 3600)  # 7 días
JWT_KEY_ROTATION_DAYS = env.int("JWT_KEY_ROTATION_DAYS", default=90)

# ---------- Redis (rate limit + cache + streams) ----------
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/1")

# ---------- Cross-service event consumer ----------
# Streams Redis que el consumer escucha. Cada item es el nombre completo del
# stream (formato `events.<event_type>` por convención del dispatcher).
IAM_CONSUMER_STREAMS: list[str] = env.list(
    "IAM_CONSUMER_STREAMS",
    default=[
        "events.core.user.updated.v1",
        "events.core.user.deleted.v1",
        "events.core.tenant.updated.v1",
    ],
)
IAM_CONSUMER_BLOCK_MS = env.int("IAM_CONSUMER_BLOCK_MS", default=5000)
IAM_CONSUMER_BATCH = env.int("IAM_CONSUMER_BATCH", default=50)

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": True,
        },
        "KEY_PREFIX": "iam-service",
    }
}
