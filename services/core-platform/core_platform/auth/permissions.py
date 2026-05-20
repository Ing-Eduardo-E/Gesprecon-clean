"""Permission classes basadas en JWT."""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from .jwt_validator import RemoteUser


class IsAuthenticatedJWT(BasePermission):
    """Acepta sólo `RemoteUser` autenticado (vía JWTAuthentication)."""

    message = "Token JWT inválido o ausente."

    def has_permission(self, request, _view) -> bool:
        user = getattr(request, "user", None)
        return isinstance(user, RemoteUser) and user.is_authenticated


class IsAuthenticatedJWTOrReadOnly(BasePermission):
    """Lectura pública, escritura requiere JWT."""

    def has_permission(self, request, _view) -> bool:
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        user = getattr(request, "user", None)
        return isinstance(user, RemoteUser) and user.is_authenticated


class HasScope(BasePermission):
    """Requiere un scope específico en el JWT.

    Uso:
        class MyView(ViewSet):
            permission_classes = [IsAuthenticatedJWT, HasScope]
            required_scope = "core:empresas:write"
    """

    def has_permission(self, request, view) -> bool:
        required = getattr(view, "required_scope", None)
        if not required:
            return True
        user = getattr(request, "user", None)
        if not isinstance(user, RemoteUser):
            return False
        return user.has_scope(required)
