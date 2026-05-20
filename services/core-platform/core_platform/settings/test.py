"""Settings test — DB de test, cache LocMem, TenantRunner y JWKS no-op."""

from .base import *  # noqa: F401, F403

DEBUG = False
ENVIRONMENT = "test"
SECRET_KEY = "test-secret"  # noqa: S105

# Nota: django-tenants 3.x no expone un TestRunner propio; `TenantTestCase`
# crea y migra el schema del tenant en `setUpClass`. Usamos el runner por defecto.
TEST_RUNNER = "django.test.runner.DiscoverRunner"

DATABASES["default"]["NAME"] = "core_platform_db"  # noqa: F405
DATABASES["default"]["TEST"] = {"NAME": "test_core_platform_db"}  # noqa: F405

CACHES = {  # noqa: F811
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "test",
    }
}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# JWKS: tests inyectan singleton; nunca debería golpear red.
JWKS_URL = "http://jwks.invalid/keys"
JWKS_CACHE_TTL_SECONDS = 300

ALLOWED_HOSTS = ["*"]

# Silenciar logs ruidosos en la suite.
LOGGING = {  # noqa: F811
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"null": {"class": "logging.NullHandler"}},
    "root": {"handlers": ["null"], "level": "CRITICAL"},
}
