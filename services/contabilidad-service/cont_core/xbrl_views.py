"""Views F3.5.j — XBRL, IFE, cierre anual y apertura."""

from __future__ import annotations

from django.core.files.base import ContentFile
from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request, user_id_from_request

from .cierre_service import CierreAnualError, CierreAnualService
from .ife_service import IFEService
from .models import (
    EstadoEnvioReporte,
    IFEGenerado,
    ReglaXBRL,
    XBRLGenerado,
)
from .xbrl_serializers import (
    AperturaSerializer,
    CierreAnualSerializer,
    GenerarReportePeriodoSerializer,
    IFEGeneradoSerializer,
    ReglaXBRLSerializer,
    XBRLGeneradoSerializer,
)
from .xbrl_service import XBRLService
from .event_emitter import emit
from .events import (
    EVENT_APERTURA_EJECUTADA,
    EVENT_CIERRE_ANUAL_EJECUTADO,
    EVENT_IFE_GENERADO,
    EVENT_XBRL_R414_GENERADO,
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
}


class ReglaXBRLViewSet(viewsets.ModelViewSet):
    """CRUD de reglas XBRL R414."""

    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = CRUD_SCOPES
    queryset = ReglaXBRL.objects.all()
    serializer_class = ReglaXBRLSerializer

    def get_queryset(self):
        tenant_id = tenant_id_from_request(self.request)
        return super().get_queryset().filter(tenant_id=tenant_id)


class XBRLGeneradoViewSet(viewsets.ReadOnlyModelViewSet):
    """Lectura de archivos XBRL R414 ya generados."""

    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    required_scope = SCOPE_READ
    scope_per_action = {"list": SCOPE_READ, "retrieve": SCOPE_READ}
    queryset = XBRLGenerado.objects.all()
    serializer_class = XBRLGeneradoSerializer

    def get_queryset(self):
        tenant_id = tenant_id_from_request(self.request)
        return super().get_queryset().filter(tenant_id=tenant_id)


class IFEGeneradoViewSet(viewsets.ReadOnlyModelViewSet):
    """Lectura de IFEs trimestrales ya generados."""

    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    required_scope = SCOPE_READ
    scope_per_action = {"list": SCOPE_READ, "retrieve": SCOPE_READ}
    queryset = IFEGenerado.objects.all()
    serializer_class = IFEGeneradoSerializer

    def get_queryset(self):
        tenant_id = tenant_id_from_request(self.request)
        return super().get_queryset().filter(tenant_id=tenant_id)


# ----------------------------------------------------------------------
# Acciones de generación
# ----------------------------------------------------------------------


class _BaseSecureAPIView(APIView):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    required_scope = SCOPE_WRITE


class XBRLGenerarAPIView(_BaseSecureAPIView):
    """POST /xbrl/generar/ — genera (o regenera) el XBRL R414 trimestral."""

    def post(self, request):
        body = GenerarReportePeriodoSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        vigencia = body.validated_data["vigencia"]
        trimestre = body.validated_data["trimestre"]
        tenant_id = tenant_id_from_request(request)
        user_id = user_id_from_request(request)

        contenido, hash_, payload = XBRLService.generar_r414(
            tenant_id=tenant_id, vigencia=vigencia, trimestre=trimestre,
        )

        registro, _created = XBRLGenerado.objects.get_or_create(
            tenant_id=tenant_id,
            vigencia=vigencia,
            trimestre=trimestre,
            defaults={
                "hash_sha256": hash_,
                "payload": payload,
                "estado": EstadoEnvioReporte.GENERADO,
                "created_by": user_id,
                "updated_by": user_id,
            },
        )
        # Reescribimos archivo y hash si cambió.
        registro.hash_sha256 = hash_
        registro.payload = payload
        registro.estado = EstadoEnvioReporte.GENERADO
        registro.archivo.save(
            f"xbrl_r414_{vigencia}_T{trimestre}.xml",
            ContentFile(contenido),
            save=False,
        )
        registro.updated_by = user_id
        registro.save()
        emit(
            EVENT_XBRL_R414_GENERADO,
            tenant_id=tenant_id,
            resource_id=registro.id,
            payload={
                "vigencia": vigencia,
                "trimestre": trimestre,
                "hash_sha256": hash_,
                "estado": registro.estado,
            },
            dedupe_key=(
                f"{EVENT_XBRL_R414_GENERADO}:{tenant_id}:{vigencia}:{trimestre}:{hash_}"
            ),
        )
        return Response(
            XBRLGeneradoSerializer(registro).data,
            status=status.HTTP_201_CREATED,
        )


class IFEGenerarAPIView(_BaseSecureAPIView):
    """POST /ife/generar/ — genera (o regenera) el IFE trimestral."""

    def post(self, request):
        body = GenerarReportePeriodoSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        vigencia = body.validated_data["vigencia"]
        trimestre = body.validated_data["trimestre"]
        tenant_id = tenant_id_from_request(request)
        user_id = user_id_from_request(request)

        contenido, hash_, payload = IFEService.generar(
            tenant_id=tenant_id, vigencia=vigencia, trimestre=trimestre,
        )

        registro, _created = IFEGenerado.objects.get_or_create(
            tenant_id=tenant_id,
            vigencia=vigencia,
            trimestre=trimestre,
            defaults={
                "hash_sha256": hash_,
                "payload": payload,
                "estado": EstadoEnvioReporte.GENERADO,
                "created_by": user_id,
                "updated_by": user_id,
            },
        )
        registro.hash_sha256 = hash_
        registro.payload = payload
        registro.estado = EstadoEnvioReporte.GENERADO
        registro.archivo.save(
            f"ife_{vigencia}_T{trimestre}.json",
            ContentFile(contenido),
            save=False,
        )
        registro.updated_by = user_id
        registro.save()
        emit(
            EVENT_IFE_GENERADO,
            tenant_id=tenant_id,
            resource_id=registro.id,
            payload={
                "vigencia": vigencia,
                "trimestre": trimestre,
                "hash_sha256": hash_,
                "estado": registro.estado,
            },
            dedupe_key=(
                f"{EVENT_IFE_GENERADO}:{tenant_id}:{vigencia}:{trimestre}:{hash_}"
            ),
        )
        return Response(
            IFEGeneradoSerializer(registro).data,
            status=status.HTTP_201_CREATED,
        )


class CierreAnualAPIView(_BaseSecureAPIView):
    """POST /cierre-anual/ — cancela clases 4/5/6/7 contra resultado."""

    def post(self, request):
        body = CierreAnualSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        tenant_id = tenant_id_from_request(request)
        user_id = user_id_from_request(request)
        try:
            comprobante = CierreAnualService.ejecutar(
                tenant_id=tenant_id,
                vigencia=body.validated_data["vigencia"],
                user_id=user_id,
            )
        except CierreAnualError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        emit(
            EVENT_CIERRE_ANUAL_EJECUTADO,
            tenant_id=tenant_id,
            resource_id=comprobante.id,
            payload={
                "comprobante_id": str(comprobante.id),
                "numero": comprobante.numero,
                "vigencia": comprobante.vigencia,
                "estado": comprobante.estado,
            },
            dedupe_key=(
                f"{EVENT_CIERRE_ANUAL_EJECUTADO}:{tenant_id}:{comprobante.vigencia}"
            ),
        )
        return Response(
            {
                "comprobante_id": str(comprobante.id),
                "numero": comprobante.numero,
                "vigencia": comprobante.vigencia,
                "estado": comprobante.estado,
                "origen_referencia": comprobante.origen_referencia,
                "origen_id": comprobante.origen_id,
            },
            status=status.HTTP_201_CREATED,
        )


class AperturaAPIView(_BaseSecureAPIView):
    """POST /apertura/ — reabre clases 1/2/3 en la vigencia siguiente."""

    def post(self, request):
        body = AperturaSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        tenant_id = tenant_id_from_request(request)
        user_id = user_id_from_request(request)
        try:
            comprobante = CierreAnualService.apertura(
                tenant_id=tenant_id,
                vigencia_siguiente=body.validated_data["vigencia_siguiente"],
                user_id=user_id,
            )
        except CierreAnualError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        emit(
            EVENT_APERTURA_EJECUTADA,
            tenant_id=tenant_id,
            resource_id=comprobante.id,
            payload={
                "comprobante_id": str(comprobante.id),
                "numero": comprobante.numero,
                "vigencia_siguiente": comprobante.vigencia,
                "estado": comprobante.estado,
            },
            dedupe_key=(
                f"{EVENT_APERTURA_EJECUTADA}:{tenant_id}:{comprobante.vigencia}"
            ),
        )
        return Response(
            {
                "comprobante_id": str(comprobante.id),
                "numero": comprobante.numero,
                "vigencia": comprobante.vigencia,
                "estado": comprobante.estado,
                "origen_referencia": comprobante.origen_referencia,
                "origen_id": comprobante.origen_id,
            },
            status=status.HTTP_201_CREATED,
        )
