from __future__ import annotations

from clasificadores.models import ClasificadorPresupuestal
from clasificadores.serializers import ClasificadorSerializer
from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet


class ClasificadorViewSet(TenantOwnedViewSet):
    queryset = ClasificadorPresupuestal.objects.all()
    serializer_class = ClasificadorSerializer
    filterset_fields = ["nivel"]

    def perform_create(self, serializer):
        serializer.save(
            tenant_id=tenant_id_from_request(self.request),
            created_by=user_id_from_request(self.request),
            updated_by=user_id_from_request(self.request),
        )

    def perform_update(self, serializer):
        serializer.save(updated_by=user_id_from_request(self.request))
