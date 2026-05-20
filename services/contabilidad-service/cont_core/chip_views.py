"""ViewSets CHIP / BDME / ECIC (F3.5.h)."""

from __future__ import annotations

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request

from .chip_serializers import (
    CalendarioReportesSerializer,
    CambioRelevanteCGNSerializer,
    DeudorMorosoBDMESerializer,
    EstadoReporteSerializer,
    EvaluacionECICSerializer,
    ReporteGeneradoSerializer,
)
from .chip_service import (
    ECICValidationError,
    ReporteGeneradoService,
)
from .event_emitter import emit
from .events import (
    EVENT_CHIP_BDME_GENERADO,
    EVENT_CHIP_CAMBIOS_GENERADO,
    EVENT_CHIP_ECIC_GENERADO,
)
from .models import (
    CalendarioReportes,
    CambioRelevanteCGN,
    DeudorMorosoBDME,
    EvaluacionECIC,
    ReporteGenerado,
)

SCOPE_READ = "contabilidad.read"
SCOPE_WRITE = "contabilidad.write"

CRUD_SCOPES = {
    "list": SCOPE_READ,
    "retrieve": SCOPE_READ,
    "create": SCOPE_WRITE,
    "update": SCOPE_WRITE,
    "partial_update": SCOPE_WRITE,
    "destroy": SCOPE_WRITE,
    "generar": SCOPE_WRITE,
    "enviar": SCOPE_WRITE,
    "registrar_estado": SCOPE_WRITE,
}


_EVENTO_POR_TIPO_REPORTE = {
    "BDME": EVENT_CHIP_BDME_GENERADO,
    "ECIC": EVENT_CHIP_ECIC_GENERADO,
    "CAMBIOS": EVENT_CHIP_CAMBIOS_GENERADO,
}


class _BaseChipViewSet(viewsets.ModelViewSet):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = CRUD_SCOPES

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        return qs.filter(tenant_id=tenant_id)


class DeudorMorosoBDMEViewSet(_BaseChipViewSet):
    queryset = DeudorMorosoBDME.objects.all()
    serializer_class = DeudorMorosoBDMESerializer


class EvaluacionECICViewSet(_BaseChipViewSet):
    queryset = EvaluacionECIC.objects.all()
    serializer_class = EvaluacionECICSerializer


class CambioRelevanteCGNViewSet(_BaseChipViewSet):
    queryset = CambioRelevanteCGN.objects.all()
    serializer_class = CambioRelevanteCGNSerializer


class ReporteGeneradoViewSet(_BaseChipViewSet):
    queryset = ReporteGenerado.objects.all()
    serializer_class = ReporteGeneradoSerializer

    @action(detail=True, methods=["post"], url_path="generar")
    def generar(self, request, pk=None):
        reporte = self.get_object()
        try:
            ReporteGeneradoService.registrar_generacion(reporte)
        except ECICValidationError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        except ValueError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        evento = _EVENTO_POR_TIPO_REPORTE.get(reporte.tipo_reporte)
        if evento:
            emit(
                evento,
                tenant_id=reporte.tenant_id,
                resource_id=reporte.id,
                payload={
                    "tipo_reporte": reporte.tipo_reporte,
                    "vigencia": reporte.vigencia,
                    "mes": reporte.mes,
                    "hash_contenido": reporte.hash_contenido,
                    "estado": reporte.estado,
                },
                dedupe_key=(
                    f"{evento}:{reporte.tenant_id}:{reporte.id}:"
                    f"{reporte.hash_contenido or 'sin-hash'}"
                ),
            )
        return Response(self.get_serializer(reporte).data)

    @action(detail=True, methods=["post"], url_path="enviar")
    def enviar(self, request, pk=None):
        reporte = self.get_object()
        try:
            ReporteGeneradoService.registrar_envio(reporte)
        except ValueError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(self.get_serializer(reporte).data)

    @action(detail=True, methods=["post"], url_path="estado", serializer_class=EstadoReporteSerializer)
    def registrar_estado(self, request, pk=None):
        reporte = self.get_object()
        body = EstadoReporteSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        try:
            ReporteGeneradoService.registrar_estado(
                reporte,
                estado=body.validated_data["estado"],
                respuesta=body.validated_data.get("respuesta", ""),
            )
        except ValueError as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        return Response(ReporteGeneradoSerializer(reporte).data)


class CalendarioReportesViewSet(_BaseChipViewSet):
    queryset = CalendarioReportes.objects.all()
    serializer_class = CalendarioReportesSerializer
