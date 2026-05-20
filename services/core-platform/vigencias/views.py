"""ViewSet de VigenciaFiscal."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone
from django_filters import rest_framework as df
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from common.pagination import StandardPagination
from core_platform.auth.permissions import IsAuthenticatedJWT

from .events import emit_vigencia_closed, emit_vigencia_opened
from .models import EstadoVigencia, VigenciaFiscal
from .serializers import VigenciaFiscalSerializer


class VigenciaFiscalFilter(df.FilterSet):
    empresa = df.UUIDFilter(field_name="empresa_id")
    estado = df.CharFilter(field_name="estado", lookup_expr="iexact")
    anio = df.NumberFilter(field_name="anio")
    anio_min = df.NumberFilter(field_name="anio", lookup_expr="gte")
    anio_max = df.NumberFilter(field_name="anio", lookup_expr="lte")

    class Meta:
        model = VigenciaFiscal
        fields = ["empresa", "estado", "anio", "anio_min", "anio_max"]


@extend_schema_view(
    list=extend_schema(tags=["vigencias"], summary="Listar vigencias del tenant"),
    retrieve=extend_schema(tags=["vigencias"], summary="Detalle de vigencia"),
    create=extend_schema(tags=["vigencias"], summary="Crear vigencia"),
    partial_update=extend_schema(tags=["vigencias"], summary="Actualizar vigencia"),
    destroy=extend_schema(tags=["vigencias"], summary="Eliminar vigencia (sólo si BORRADOR)"),
)
class VigenciaFiscalViewSet(viewsets.ModelViewSet):
    """Operaciones sobre vigencias fiscales (TENANT — opera dentro del schema del tenant)."""

    queryset = VigenciaFiscal.objects.select_related("empresa").order_by("-anio")
    serializer_class = VigenciaFiscalSerializer
    permission_classes = [IsAuthenticatedJWT]
    pagination_class = StandardPagination
    filterset_class = VigenciaFiscalFilter
    lookup_field = "id"

    def perform_create(self, serializer):
        with transaction.atomic():
            vig = serializer.save()
            if vig.estado == EstadoVigencia.ABIERTA:
                emit_vigencia_opened(vig)

    @extend_schema(tags=["vigencias"], summary="Cerrar vigencia (Decreto 111/1996 Art. 84)")
    @action(detail=True, methods=["post"], url_path="cerrar")
    def cerrar(self, request, id=None):
        vig = self.get_object()
        if vig.estado == EstadoVigencia.CERRADA:
            return Response(
                {"error": "already_closed", "detail": "La vigencia ya está cerrada."},
                status=status.HTTP_409_CONFLICT,
            )
        with transaction.atomic():
            vig.estado = EstadoVigencia.CERRADA
            vig.fecha_cierre = timezone.localdate()
            vig.save(update_fields=["estado", "fecha_cierre", "updated_at"])
            emit_vigencia_closed(vig)
        return Response(self.get_serializer(vig).data)

    @extend_schema(tags=["vigencias"], summary="Reabrir vigencia (auditoría)")
    @action(detail=True, methods=["post"], url_path="abrir")
    def abrir(self, request, id=None):
        vig = self.get_object()
        if vig.estado == EstadoVigencia.ABIERTA:
            return Response(
                {"error": "already_open", "detail": "La vigencia ya está abierta."},
                status=status.HTTP_409_CONFLICT,
            )
        existe_otra = (
            VigenciaFiscal.objects
            .filter(empresa_id=vig.empresa_id, estado=EstadoVigencia.ABIERTA)
            .exclude(pk=vig.pk)
            .exists()
        )
        if existe_otra:
            return Response(
                {"error": "conflict", "detail": "Ya existe otra vigencia ABIERTA para esta empresa."},
                status=status.HTTP_409_CONFLICT,
            )
        with transaction.atomic():
            vig.estado = EstadoVigencia.ABIERTA
            if not vig.fecha_apertura:
                vig.fecha_apertura = timezone.localdate()
            vig.save(update_fields=["estado", "fecha_apertura", "updated_at"])
            emit_vigencia_opened(vig)
        return Response(self.get_serializer(vig).data)
