"""WSGI fallback."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "presupuesto_service.settings.prod")
application = get_wsgi_application()
