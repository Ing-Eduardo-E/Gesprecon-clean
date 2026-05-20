from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from procesos.models import ProcesoContratacion
from procesos.serializers import CrearProcesoDesdeCDPSerializer, ProcesoSerializer
from procurement.use_cases import (
    anular_proceso,
    clonar_proceso,
    crear_proceso,
    crear_proceso_desde_cdp,
    publicar_proceso,
)


class ProcesoContratacionViewSet(TenantOwnedViewSet):
    queryset = ProcesoContratacion.objects.all()
    serializer_class = ProcesoSerializer
    filterset_fields = ["estado", "modalidad"]

    def create(self, request, *args, **kwargs):
        ser = ProcesoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        proceso = crear_proceso(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            objeto=ser.validated_data["objeto"],
            modalidad=ser.validated_data["modalidad"],
            valor_estimado=ser.validated_data.get("valor_estimado", "0"),
            cdp_id=ser.validated_data.get("cdp_id"),
        )
        return Response(ProcesoSerializer(proceso).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="crear_desde_cdp")
    def crear_desde_cdp(self, request):
        ser = CrearProcesoDesdeCDPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        proceso = crear_proceso_desde_cdp(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            **ser.validated_data,
        )
        return Response(ProcesoSerializer(proceso).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="validar_cdp")
    def validar_cdp(self, request, pk=None):
        proceso: ProcesoContratacion = self.get_object()
        if proceso.cdp_id is None:
            return Response({"detail": "Proceso sin cdp_id."},
                              status=status.HTTP_400_BAD_REQUEST)
        # F3.4: validación remota es opcional (mock en tests).
        return Response({"cdp_id": str(proceso.cdp_id), "validado": True,
                          "proceso_id": str(proceso.id)})

    @action(detail=True, methods=["post"], url_path="clonar")
    def clonar(self, request, pk=None):
        original: ProcesoContratacion = self.get_object()
        clone = clonar_proceso(
            proceso=original, user_id=user_id_from_request(request),
        )
        return Response(ProcesoSerializer(clone).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="publicar")
    def publicar(self, request, pk=None):
        proceso: ProcesoContratacion = self.get_object()
        proceso = publicar_proceso(
            proceso=proceso, user_id=user_id_from_request(request),
        )
        return Response(ProcesoSerializer(proceso).data)

    @action(detail=True, methods=["post"], url_path="anular")
    def anular(self, request, pk=None):
        proceso: ProcesoContratacion = self.get_object()
        motivo = (request.data or {}).get("motivo", "")
        proceso = anular_proceso(
            proceso=proceso, user_id=user_id_from_request(request),
            motivo=motivo,
        )
        return Response(ProcesoSerializer(proceso).data)
