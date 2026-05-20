"""Endpoints read-only de proyecciones (F3.1).

Exponen ``UserRead`` y ``Empresa`` para que otros servicios (incluido
front-end o gateways) puedan resolver ``tenant_id → schema_name → domain``
y descubrir usuarios sin golpear iam-service.

Scopes:
- ``iam.read``  → list (lista paginada)
- ``iam.admin`` → retrieve (detalle individual)
"""

from __future__ import annotations

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets

from core_platform.auth.jwt_validator import JWTAuthentication
from core_platform.auth.permissions import HasScope, IsAuthenticatedJWT
from tenants.models import Empresa
from user_readmodel.models import UserRead
from user_readmodel.serializers import TenantReadSerializer, UserReadSerializer


class _ScopePerActionMixin:
    """ViewSet helper: distinto ``required_scope`` por action."""

    scope_per_action: dict[str, str] = {}
    default_scope: str = "iam.read"

    @property
    def required_scope(self) -> str:
        return self.scope_per_action.get(self.action, self.default_scope)


class UserReadViewSet(_ScopePerActionMixin, viewsets.ReadOnlyModelViewSet):
    queryset = UserRead.objects.all().order_by("email")
    serializer_class = UserReadSerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticatedJWT, HasScope]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["tenant_id", "is_active"]

    scope_per_action = {
        "list": "iam.read",
        "retrieve": "iam.admin",
    }


class TenantReadViewSet(_ScopePerActionMixin, viewsets.ReadOnlyModelViewSet):
    queryset = Empresa.objects.all().order_by("nombre")
    serializer_class = TenantReadSerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticatedJWT, HasScope]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["activa"]

    scope_per_action = {
        "list": "iam.read",
        "retrieve": "iam.admin",
    }
