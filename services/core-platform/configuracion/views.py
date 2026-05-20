"""ViewSets de configuración (TENANT)."""

from __future__ import annotations

from django.db import transaction
from django_filters import rest_framework as df
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from common.pagination import StandardPagination
from core_platform.auth.permissions import IsAuthenticatedJWT

from .events import emit_festivo_created, emit_festivo_deleted
from .models import (
    ConfiguracionDiasLaboralesHistorial,
    FestivoEmpresa,
    ResponsableRolDocumento,
    ResponsableSistema,
)
from .serializers import (
    ConfiguracionDiasLaboralesHistorialSerializer,
    FestivoEmpresaSerializer,
    ResponsableRolDocumentoSerializer,
    ResponsableSistemaSerializer,
)


# ---------- Festivos ----------

class FestivoEmpresaFilter(df.FilterSet):
    empresa = df.UUIDFilter(field_name="empresa_id")
    activo = df.BooleanFilter()
    es_recurrente = df.BooleanFilter()
    anio = df.NumberFilter(field_name="fecha", lookup_expr="year")
    mes = df.NumberFilter(field_name="fecha", lookup_expr="month")

    class Meta:
        model = FestivoEmpresa
        fields = ["empresa", "activo", "es_recurrente", "anio", "mes"]


@extend_schema_view(
    list=extend_schema(tags=["festivos"], summary="Listar festivos de empresa"),
    retrieve=extend_schema(tags=["festivos"], summary="Detalle de festivo"),
    create=extend_schema(tags=["festivos"], summary="Crear festivo de empresa"),
    partial_update=extend_schema(tags=["festivos"], summary="Actualizar festivo"),
    destroy=extend_schema(tags=["festivos"], summary="Eliminar festivo"),
)
class FestivoEmpresaViewSet(viewsets.ModelViewSet):
    queryset = FestivoEmpresa.objects.all().order_by("fecha")
    serializer_class = FestivoEmpresaSerializer
    permission_classes = [IsAuthenticatedJWT]
    pagination_class = StandardPagination
    filterset_class = FestivoEmpresaFilter
    lookup_field = "id"

    def perform_create(self, serializer):
        with transaction.atomic():
            festivo = serializer.save()
            emit_festivo_created(festivo)

    def perform_destroy(self, instance):
        festivo_id = instance.id
        empresa_id = instance.empresa_id
        with transaction.atomic():
            instance.delete()
            emit_festivo_deleted(festivo_id, empresa_id)


# ---------- Configuración de días laborales (historial) ----------

class ConfiguracionDiasLaboralesHistorialFilter(df.FilterSet):
    empresa = df.UUIDFilter(field_name="empresa_id")
    activo = df.BooleanFilter()

    class Meta:
        model = ConfiguracionDiasLaboralesHistorial
        fields = ["empresa", "activo", "tipo_horario"]


@extend_schema_view(
    list=extend_schema(tags=["configuracion"], summary="Historial de configuración de días laborales"),
    retrieve=extend_schema(tags=["configuracion"], summary="Detalle de configuración"),
    create=extend_schema(tags=["configuracion"], summary="Crear configuración"),
    partial_update=extend_schema(tags=["configuracion"], summary="Actualizar configuración"),
    destroy=extend_schema(tags=["configuracion"], summary="Eliminar configuración"),
)
class ConfiguracionDiasLaboralesHistorialViewSet(viewsets.ModelViewSet):
    queryset = ConfiguracionDiasLaboralesHistorial.objects.all().order_by("-fecha_inicio_vigencia")
    serializer_class = ConfiguracionDiasLaboralesHistorialSerializer
    permission_classes = [IsAuthenticatedJWT]
    pagination_class = StandardPagination
    filterset_class = ConfiguracionDiasLaboralesHistorialFilter
    lookup_field = "id"


# ---------- Responsables del sistema ----------

class ResponsableSistemaFilter(df.FilterSet):
    empresa = df.UUIDFilter(field_name="empresa_id")
    tipo_responsable = df.CharFilter(lookup_expr="iexact")
    tipo_vinculo = df.CharFilter(lookup_expr="iexact")
    es_activo = df.BooleanFilter()

    class Meta:
        model = ResponsableSistema
        fields = ["empresa", "tipo_responsable", "tipo_vinculo", "es_activo"]


@extend_schema_view(
    list=extend_schema(tags=["configuracion"], summary="Listar responsables del sistema"),
    retrieve=extend_schema(tags=["configuracion"], summary="Detalle de responsable"),
    create=extend_schema(tags=["configuracion"], summary="Crear responsable"),
    partial_update=extend_schema(tags=["configuracion"], summary="Actualizar responsable"),
    destroy=extend_schema(tags=["configuracion"], summary="Desactivar responsable"),
)
class ResponsableSistemaViewSet(viewsets.ModelViewSet):
    queryset = (
        ResponsableSistema.objects
        .prefetch_related("roles_documento")
        .order_by("orden_visualizacion", "tipo_responsable")
    )
    serializer_class = ResponsableSistemaSerializer
    permission_classes = [IsAuthenticatedJWT]
    pagination_class = StandardPagination
    filterset_class = ResponsableSistemaFilter
    lookup_field = "id"


# ---------- ResponsableRolDocumento ----------

class ResponsableRolDocumentoFilter(df.FilterSet):
    responsable = df.UUIDFilter(field_name="responsable_id")
    tipo_documento = df.CharFilter(lookup_expr="iexact")
    rol = df.CharFilter(lookup_expr="iexact")

    class Meta:
        model = ResponsableRolDocumento
        fields = ["responsable", "tipo_documento", "rol"]


@extend_schema_view(
    list=extend_schema(tags=["configuracion"], summary="Listar asignaciones de rol×documento"),
    retrieve=extend_schema(tags=["configuracion"], summary="Detalle de asignación"),
    create=extend_schema(tags=["configuracion"], summary="Asignar rol a responsable para tipo de documento"),
    partial_update=extend_schema(tags=["configuracion"], summary="Actualizar asignación"),
    destroy=extend_schema(tags=["configuracion"], summary="Eliminar asignación"),
)
class ResponsableRolDocumentoViewSet(viewsets.ModelViewSet):
    queryset = ResponsableRolDocumento.objects.select_related("responsable").order_by("tipo_documento", "orden")
    serializer_class = ResponsableRolDocumentoSerializer
    permission_classes = [IsAuthenticatedJWT]
    pagination_class = StandardPagination
    filterset_class = ResponsableRolDocumentoFilter
    lookup_field = "id"
