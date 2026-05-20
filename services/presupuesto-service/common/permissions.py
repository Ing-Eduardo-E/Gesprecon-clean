"""Permisos basados en scopes JWT."""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from .authentication import RemoteUser


class IsAuthenticatedRemote(BasePermission):
    message = "Token JWT inválido o ausente."

    def has_permission(self, request, _view) -> bool:
        user = getattr(request, "user", None)
        return isinstance(user, RemoteUser) and user.is_authenticated


class HasScopePerAction(BasePermission):
    """Lee `view.scope_per_action[action] | view.required_scope`."""

    message = "Faltan scopes para acceder a este recurso."

    def has_permission(self, request, view) -> bool:
        required = None
        scope_map = getattr(view, "scope_per_action", None)
        if scope_map and getattr(view, "action", None):
            required = scope_map.get(view.action)
        if required is None:
            required = getattr(view, "required_scope", None)
        if required is None:
            return True
        user = getattr(request, "user", None)
        if not isinstance(user, RemoteUser):
            return False
        return user.has_scope(required)
