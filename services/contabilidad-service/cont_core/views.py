"""ViewSets del núcleo contable."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.authentication import RemoteJWTAuthentication
from common.permissions import HasScopePerAction, IsAuthenticatedRemote
from common.tenant import tenant_id_from_request, user_id_from_request

from .models import (
    ComprobanteContable,
    ConfiguracionContable,
    EstadoComprobante,
    EstadoPeriodo,
    PeriodoContable,
    PlanCuentas,
    TipoComprobante,
)
from .serializers import (
    AnularSerializer,
    ComprobanteContableSerializer,
    ConfiguracionContableSerializer,
    ContabilizarSerializer,
    PeriodoContableSerializer,
    PlanCuentasSerializer,
    TipoComprobanteSerializer,
)
from .validators import (
    validar_comprobante_editable,
    validar_partida_doble,
    validar_periodo_abierto,
)

SCOPE_READ = "contabilidad.read"
SCOPE_WRITE = "contabilidad.write"

DEFAULT_SCOPES = {
    "list": SCOPE_READ,
    "retrieve": SCOPE_READ,
    "create": SCOPE_WRITE,
    "update": SCOPE_WRITE,
    "partial_update": SCOPE_WRITE,
    "destroy": SCOPE_WRITE,
    "cerrar": SCOPE_WRITE,
    "abrir": SCOPE_WRITE,
    "contabilizar": SCOPE_WRITE,
    "anular": SCOPE_WRITE,
}


class _BaseContabViewSet(viewsets.ModelViewSet):
    authentication_classes = [RemoteJWTAuthentication]
    permission_classes = [IsAuthenticatedRemote, HasScopePerAction]
    scope_per_action = DEFAULT_SCOPES

    def get_queryset(self):
        qs = super().get_queryset()
        tenant_id = tenant_id_from_request(self.request)
        return qs.filter(tenant_id=tenant_id)


# ----------------------------------------------------------------------
# Plan de cuentas
# ----------------------------------------------------------------------


class PlanCuentasViewSet(_BaseContabViewSet):
    queryset = PlanCuentas.objects.all()
    serializer_class = PlanCuentasSerializer


# ----------------------------------------------------------------------
# Tipo de comprobante
# ----------------------------------------------------------------------


class TipoComprobanteViewSet(_BaseContabViewSet):
    queryset = TipoComprobante.objects.all()
    serializer_class = TipoComprobanteSerializer


# ----------------------------------------------------------------------
# Período
# ----------------------------------------------------------------------


class PeriodoContableViewSet(_BaseContabViewSet):
    queryset = PeriodoContable.objects.all()
    serializer_class = PeriodoContableSerializer

    @action(detail=True, methods=["post"], url_path="cerrar")
    def cerrar(self, request, pk=None):
        periodo = self.get_object()
        if periodo.estado == EstadoPeriodo.CERRADA:
            return Response(
                {"detail": "El período ya está CERRADO."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            periodo.estado = EstadoPeriodo.CERRADA
            periodo.fecha_cierre = timezone.localdate()
            periodo.cerrado_by = user_id_from_request(request)
            periodo.updated_by = user_id_from_request(request)
            periodo.save(
                update_fields=[
                    "estado",
                    "fecha_cierre",
                    "cerrado_by",
                    "updated_by",
                    "updated_at",
                ]
            )
        return Response(self.get_serializer(periodo).data)

    @action(detail=True, methods=["post"], url_path="abrir")
    def abrir(self, request, pk=None):
        periodo = self.get_object()
        if periodo.estado == EstadoPeriodo.ABIERTA:
            return Response(
                {"detail": "El período ya está ABIERTO."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            periodo.estado = EstadoPeriodo.ABIERTA
            periodo.fecha_apertura = timezone.localdate()
            periodo.fecha_cierre = None
            periodo.cerrado_by = None
            periodo.updated_by = user_id_from_request(request)
            periodo.save(
                update_fields=[
                    "estado",
                    "fecha_apertura",
                    "fecha_cierre",
                    "cerrado_by",
                    "updated_by",
                    "updated_at",
                ]
            )
        return Response(self.get_serializer(periodo).data)


# ----------------------------------------------------------------------
# Configuración (singleton por tenant)
# ----------------------------------------------------------------------


class ConfiguracionContableViewSet(_BaseContabViewSet):
    """Singleton por tenant — sólo list/retrieve/create/partial_update."""

    queryset = ConfiguracionContable.objects.all()
    serializer_class = ConfiguracionContableSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]


# ----------------------------------------------------------------------
# Comprobante contable
# ----------------------------------------------------------------------


class ComprobanteContableViewSet(_BaseContabViewSet):
    queryset = ComprobanteContable.objects.all().prefetch_related("asientos")
    serializer_class = ComprobanteContableSerializer

    def perform_destroy(self, instance):
        validar_comprobante_editable(instance.estado)
        instance.delete()

    @action(
        detail=True,
        methods=["post"],
        url_path="contabilizar",
        serializer_class=ContabilizarSerializer,
    )
    def contabilizar(self, request, pk=None):
        comprobante = self.get_object()
        if comprobante.estado == EstadoComprobante.CONTABILIZADO:
            return Response(
                {"detail": "El comprobante ya está CONTABILIZADO."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if comprobante.estado == EstadoComprobante.ANULADO:
            return Response(
                {"detail": "No se puede contabilizar un comprobante ANULADO."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Recargamos el período (puede haberse cerrado entre creación y contabilización).
        periodo = PeriodoContable.objects.get(pk=comprobante.periodo_id)
        validar_periodo_abierto(periodo)

        asientos = list(comprobante.asientos.all())
        if not asientos:
            return Response(
                {"detail": "El comprobante no tiene asientos."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        validar_partida_doble(asientos)

        with transaction.atomic():
            comprobante.estado = EstadoComprobante.CONTABILIZADO
            comprobante.contabilizado_at = timezone.now()
            comprobante.contabilizado_by = user_id_from_request(request)
            comprobante.updated_by = user_id_from_request(request)
            comprobante.save(
                update_fields=[
                    "estado",
                    "contabilizado_at",
                    "contabilizado_by",
                    "updated_by",
                    "updated_at",
                ]
            )
        return Response(
            ComprobanteContableSerializer(comprobante, context={"request": request}).data
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="anular",
        serializer_class=AnularSerializer,
    )
    def anular(self, request, pk=None):
        comprobante = self.get_object()
        if comprobante.estado == EstadoComprobante.ANULADO:
            return Response(
                {"detail": "El comprobante ya está ANULADO."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        body = AnularSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        motivo = body.validated_data["motivo"]

        with transaction.atomic():
            comprobante.estado = EstadoComprobante.ANULADO
            comprobante.anulado_at = timezone.now()
            comprobante.anulado_by = user_id_from_request(request)
            comprobante.motivo_anulacion = motivo
            comprobante.updated_by = user_id_from_request(request)
            comprobante.save(
                update_fields=[
                    "estado",
                    "anulado_at",
                    "anulado_by",
                    "motivo_anulacion",
                    "updated_by",
                    "updated_at",
                ]
            )
        return Response(
            ComprobanteContableSerializer(comprobante, context={"request": request}).data
        )
