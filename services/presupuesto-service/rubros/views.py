from __future__ import annotations

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from rubros.models import RubroPresupuestal
from rubros.serializers import RubroSerializer


class RubroViewSet(TenantOwnedViewSet):
    queryset = RubroPresupuestal.objects.all()
    serializer_class = RubroSerializer
    filterset_fields = ["tipo", "nivel"]

    def perform_create(self, serializer):
        serializer.save(
            tenant_id=tenant_id_from_request(self.request),
            created_by=user_id_from_request(self.request),
            updated_by=user_id_from_request(self.request),
        )

    def perform_update(self, serializer):
        serializer.save(updated_by=user_id_from_request(self.request))
