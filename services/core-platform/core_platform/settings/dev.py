"""Settings dev — extiende base con DEBUG y hosts de localhost."""

from .base import *  # noqa: F401, F403

DEBUG = True
ENVIRONMENT = "development"
SECRET_KEY = "dev-secret-no-usar-en-prod"  # noqa: S105

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    ".gesprecon.localhost",   # wildcard subdominio (Django: leading dot)
    ".localhost",
    "testserver",             # cliente de tests
]

CORS_ALLOW_ALL_ORIGINS = True
