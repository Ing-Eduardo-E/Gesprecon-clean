from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from disponibilidad.services import actualizar_gasto, crear_gasto
from gastos.models import GastoPresupuestal
from gastos.serializers import GastoSerializer, GastoUpdateSerializer


class GastoViewSet(TenantOwnedViewSet):
    queryset = GastoPresupuestal.objects.select_related("rubro").all()
    serializer_class = GastoSerializer
    filterset_fields = ["estado", "rubro"]

    def get_serializer_class(self):
        if self.action in ("partial_update", "update"):
            return GastoUpdateSerializer
        return GastoSerializer

    def create(self, request, *args, **kwargs):
        ser = GastoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        gasto = crear_gasto(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            **ser.validated_data,
        )
        return Response(GastoSerializer(gasto).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        instance: GastoPresupuestal = self.get_object()
        ser = GastoUpdateSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        gasto = actualizar_gasto(
            instance, user_id=user_id_from_request(request), **ser.validated_data,
        )
        return Response(GastoSerializer(gasto).data)

    @action(detail=True, methods=["get"], url_path="disponibilidad")
    def disponibilidad(self, request, pk=None):
        gasto: GastoPresupuestal = self.get_object()
        return Response({
            "gasto_id": str(gasto.id),
            "valor_modificado": str(gasto.valor_modificado),
            "valor_comprometido": str(gasto.valor_comprometido),
            "valor_obligado": str(gasto.valor_obligado),
            "valor_pagado": str(gasto.valor_pagado),
            "disponible": str(gasto.disponible),
            "saldo_por_obligar": str(gasto.saldo_por_obligar),
            "saldo_por_pagar": str(gasto.saldo_por_pagar),
        })
