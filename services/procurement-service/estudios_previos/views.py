from __future__ import annotations

from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from estudios_previos.models import EstudioPrevio
from estudios_previos.serializers import EstudioPrevioSerializer
from procurement.use_cases import actualizar_estudio_previo, crear_estudio_previo


class _ActualizarEstudioSerializer(serializers.Serializer):
    secciones = serializers.DictField(child=serializers.CharField(allow_blank=True))


class EstudioPrevioViewSet(TenantOwnedViewSet):
    queryset = EstudioPrevio.objects.select_related("proceso").all()
    serializer_class = EstudioPrevioSerializer
    filterset_fields = ["proceso"]

    def create(self, request, *args, **kwargs):
        ser = EstudioPrevioSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        estudio = crear_estudio_previo(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            proceso=ser.validated_data["proceso"],
            secciones=ser.validated_data["secciones"],
        )
        return Response(EstudioPrevioSerializer(estudio).data,
                          status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="actualizar")
    def actualizar(self, request, pk=None):
        estudio: EstudioPrevio = self.get_object()
        ser = _ActualizarEstudioSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        nuevo = actualizar_estudio_previo(
            estudio=estudio, user_id=user_id_from_request(request),
            secciones=ser.validated_data["secciones"],
        )
        return Response(EstudioPrevioSerializer(nuevo).data,
                          status=status.HTTP_201_CREATED)

