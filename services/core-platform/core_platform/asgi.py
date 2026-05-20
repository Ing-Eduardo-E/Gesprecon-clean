"""ASGI entrypoint (gunicorn + uvicorn worker)."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core_platform.settings.prod")

application = get_asgi_application()
