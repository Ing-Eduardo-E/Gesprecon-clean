"""Exception handler global para contabilidad-service.

Convierte errores frecuentes a respuestas HTTP semánticas:
- IntegrityError (UNIQUE / FK) -> 409 Conflict
"""

from __future__ import annotations

from django.db import IntegrityError
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_handler


def contabilidad_exception_handler(exc, context):
    response = drf_default_handler(exc, context)
    if response is not None:
        return response

    if isinstance(exc, IntegrityError):
        return Response(
            {
                "detail": "Conflicto de integridad de datos.",
                "error": str(exc),
            },
            status=409,
        )

    return None
