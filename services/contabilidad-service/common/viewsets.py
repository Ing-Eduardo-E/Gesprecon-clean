"""ViewSet base con multi-tenancy + scope-per-action."""

from __future__ import annotations

from rest_framework import viewsets

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request


SCOPES_LECTURA_ESCRITURA = {
    "list": "iam.read",
    "retrieve": "iam.read",
    "create": "iam.admin",
    "update": "iam.admin",
    "partial_update": "iam.admin",
    "destroy": "iam.admin",
}


class TenantOwnedViewSet(viewsets.ModelViewSet):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = SCOPES_LECTURA_ESCRITURA

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        return qs.filter(tenant_id=tenant_id)
