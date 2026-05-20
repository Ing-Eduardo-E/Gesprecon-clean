"""Settings dev — extiende base con DEBUG y hosts de localhost."""

from .base import *  # noqa: F401, F403

DEBUG = True
ENVIRONMENT = "development"
SECRET_KEY = "dev-secret-no-usar-en-prod"  # noqa: S105

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    ".gesprecon.localhost",
    ".localhost",
    "testserver",
]

CORS_ALLOW_ALL_ORIGINS = True
