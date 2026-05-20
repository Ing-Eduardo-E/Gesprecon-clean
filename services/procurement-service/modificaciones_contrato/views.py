from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from modificaciones_contrato.models import ModificacionContrato
from modificaciones_contrato.serializers import ModificacionContratoSerializer
from procurement.use_cases import aprobar_modificacion, crear_modificacion


class ModificacionContratoViewSet(TenantOwnedViewSet):
    queryset = ModificacionContrato.objects.select_related("contrato").all()
    serializer_class = ModificacionContratoSerializer
    filterset_fields = ["contrato", "tipo"]

    def create(self, request, *args, **kwargs):
        ser = ModificacionContratoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        mod = crear_modificacion(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            contrato=ser.validated_data["contrato"],
            tipo=ser.validated_data["tipo"],
            valor=ser.validated_data["valor"],
            dias=ser.validated_data["dias"],
            descripcion=ser.validated_data.get("descripcion", ""),
            fecha=ser.validated_data["fecha"],
        )
        return Response(ModificacionContratoSerializer(mod).data,
                          status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="aprobar")
    def aprobar(self, request, pk=None):
        mod: ModificacionContrato = self.get_object()
        mod = aprobar_modificacion(
            mod=mod, user_id=user_id_from_request(request),
        )
        return Response(ModificacionContratoSerializer(mod).data)

