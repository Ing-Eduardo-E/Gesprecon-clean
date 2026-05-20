from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from disponibilidad.services import actualizar_ingreso, crear_ingreso
from ingresos.models import IngresoPresupuestal
from ingresos.serializers import IngresoSerializer, IngresoUpdateSerializer


class IngresoViewSet(TenantOwnedViewSet):
    queryset = IngresoPresupuestal.objects.select_related("rubro").all()
    serializer_class = IngresoSerializer
    filterset_fields = ["estado", "rubro"]

    def get_serializer_class(self):
        if self.action in ("partial_update", "update"):
            return IngresoUpdateSerializer
        return IngresoSerializer

    def create(self, request, *args, **kwargs):
        ser = IngresoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ingreso = crear_ingreso(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            **ser.validated_data,
        )
        return Response(IngresoSerializer(ingreso).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        instance: IngresoPresupuestal = self.get_object()
        ser = IngresoUpdateSerializer(data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ingreso = actualizar_ingreso(
            instance,
            user_id=user_id_from_request(request),
            **ser.validated_data,
        )
        return Response(IngresoSerializer(ingreso).data)
