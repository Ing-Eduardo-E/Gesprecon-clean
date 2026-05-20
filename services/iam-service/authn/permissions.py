"""Permisos basados en scopes.

``HasScope`` — clase de permiso DRF para uso en ``permission_classes``.
``require_scope`` — decorador equivalente para vistas function-based.
"""

from __future__ import annotations

from functools import wraps
from typing import Iterable

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response


def _request_scopes(request: Request) -> set[str]:
    """Devuelve los scopes del token actual (vacío si no hay sesión JWT)."""
    user = getattr(request, "user", None)
    if user is None:
        return set()
    raw = getattr(user, "token_scopes", None)
    if raw is None:
        # Fallback: leer de la DB. Útil para sesiones admin (no JWT).
        try:
            raw = user.effective_scopes()
        except AttributeError:
            raw = []
    return set(raw)


class HasScope(BasePermission):
    """Permite acceso si el usuario tiene **todos** los ``required_scopes``.

    Uso::

        class MiView(APIView):
            permission_classes = [HasScope]
            required_scopes = ["roles.read"]
    """

    message = "Faltan scopes para acceder a este recurso."

    def has_permission(self, request: Request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        required: Iterable[str] = getattr(view, "required_scopes", ()) or ()
        if not required:
            return True
        return set(required).issubset(_request_scopes(request))


def require_scope(*scopes: str):
    """Decorador para vistas function-based / @action.

    Lanza 403 sin pasar al handler si faltan scopes.
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapper(self_or_request, *args, **kwargs):
            request = (
                self_or_request.request
                if hasattr(self_or_request, "request")
                else self_or_request
            )
            if not request.user or not request.user.is_authenticated:
                return Response({"detail": "No autenticado."}, status=401)
            if not set(scopes).issubset(_request_scopes(request)):
                return Response(
                    {"detail": "Faltan scopes para acceder a este recurso.",
                     "required": list(scopes)},
                    status=403,
                )
            return view_func(self_or_request, *args, **kwargs)

        return wrapper

    return decorator
