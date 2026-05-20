from __future__ import annotations

from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from procurement.use_cases import crear_supervision, registrar_seguimiento
from supervision.models import Supervision
from supervision.serializers import SupervisionSerializer


class _RegistrarSeguimientoSerializer(serializers.Serializer):
    informe = serializers.DictField()


class SupervisionViewSet(TenantOwnedViewSet):
    queryset = Supervision.objects.select_related("contrato").all()
    serializer_class = SupervisionSerializer
    filterset_fields = ["contrato", "supervisor_id"]

    def create(self, request, *args, **kwargs):
        ser = SupervisionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        sup = crear_supervision(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            contrato=ser.validated_data["contrato"],
            supervisor_id=ser.validated_data["supervisor_id"],
        )
        return Response(SupervisionSerializer(sup).data,
                          status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="registrar_seguimiento")
    def registrar_seguimiento(self, request, pk=None):
        sup: Supervision = self.get_object()
        ser = _RegistrarSeguimientoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        sup = registrar_seguimiento(
            supervision=sup, user_id=user_id_from_request(request),
            informe=ser.validated_data["informe"],
        )
        return Response(SupervisionSerializer(sup).data)

