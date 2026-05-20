from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from liquidacion.models import Liquidacion
from liquidacion.serializers import LiquidacionSerializer
from procurement.use_cases import cerrar_liquidacion, iniciar_liquidacion


class LiquidacionViewSet(TenantOwnedViewSet):
    queryset = Liquidacion.objects.select_related("contrato").all()
    serializer_class = LiquidacionSerializer
    filterset_fields = ["contrato"]

    def create(self, request, *args, **kwargs):
        ser = LiquidacionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        liq = iniciar_liquidacion(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            contrato=ser.validated_data["contrato"],
            acta=ser.validated_data.get("acta", {}),
            fecha=ser.validated_data["fecha"],
        )
        return Response(LiquidacionSerializer(liq).data,
                          status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="cerrar")
    def cerrar(self, request, pk=None):
        liq: Liquidacion = self.get_object()
        liq = cerrar_liquidacion(
            liquidacion=liq, user_id=user_id_from_request(request),
        )
        return Response(LiquidacionSerializer(liq).data)

