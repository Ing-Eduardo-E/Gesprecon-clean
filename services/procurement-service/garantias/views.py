from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from garantias.models import Garantia
from garantias.serializers import GarantiaSerializer
from procurement.use_cases import aprobar_garantia, crear_garantia


class GarantiaViewSet(TenantOwnedViewSet):
    queryset = Garantia.objects.select_related("contrato").all()
    serializer_class = GarantiaSerializer
    filterset_fields = ["contrato", "tipo", "estado"]

    def create(self, request, *args, **kwargs):
        ser = GarantiaSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        garantia = crear_garantia(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            contrato=ser.validated_data["contrato"],
            tipo=ser.validated_data["tipo"],
            aseguradora=ser.validated_data["aseguradora"],
            numero_poliza=ser.validated_data["numero_poliza"],
            fecha_inicio=ser.validated_data["fecha_inicio"],
            fecha_fin=ser.validated_data["fecha_fin"],
            valor_asegurado=ser.validated_data["valor_asegurado"],
        )
        return Response(GarantiaSerializer(garantia).data,
                          status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="aprobar")
    def aprobar(self, request, pk=None):
        garantia: Garantia = self.get_object()
        garantia = aprobar_garantia(
            garantia=garantia, user_id=user_id_from_request(request),
        )
        return Response(GarantiaSerializer(garantia).data)

