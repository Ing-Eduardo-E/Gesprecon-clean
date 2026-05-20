"""ViewSets de Empresa + EmpresaDomain."""

from __future__ import annotations

from django.db import transaction
from django_filters import rest_framework as df
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from core_platform.auth.permissions import IsAuthenticatedJWT

from common.pagination import StandardPagination

from .events import emit_tenant_created, emit_tenant_updated
from .models import Empresa, EmpresaDomain
from .serializers import (
    EmpresaCreateSerializer,
    EmpresaDomainSerializer,
    EmpresaSerializer,
)


_TRACKED_FIELDS_TENANT_UPDATED = (
    "nombre", "razon_social", "nit", "tipo", "subtipo_entidad",
    "tipo_entidad_presupuestal", "ciudad", "departamento",
    "codigo_dane_municipio", "email", "activa", "tipo_horario",
)


class EmpresaFilter(df.FilterSet):
    activa = df.BooleanFilter(field_name="activa")
    tipo = df.CharFilter(field_name="tipo", lookup_expr="iexact")
    departamento = df.CharFilter(field_name="departamento", lookup_expr="iexact")
    q = df.CharFilter(method="filter_q")

    class Meta:
        model = Empresa
        fields = ["activa", "tipo", "departamento", "q"]

    def filter_q(self, queryset, _name, value):
        return queryset.filter(nombre__icontains=value) | queryset.filter(nit__icontains=value)


@extend_schema_view(
    list=extend_schema(tags=["empresas"], summary="Listar empresas"),
    retrieve=extend_schema(tags=["empresas"], summary="Detalle de empresa"),
    create=extend_schema(tags=["empresas"], summary="Provisionar empresa (crea schema)"),
    update=extend_schema(tags=["empresas"], summary="Reemplazar empresa"),
    partial_update=extend_schema(tags=["empresas"], summary="Actualizar empresa"),
    destroy=extend_schema(tags=["empresas"], summary="Soft-delete (marca activa=False)"),
)
class EmpresaViewSet(viewsets.ModelViewSet):
    """Operaciones sobre tenants. Sólo superadmin (validado en B5)."""

    queryset = Empresa.objects.all().order_by("nombre")
    permission_classes = [IsAuthenticatedJWT]
    pagination_class = StandardPagination
    filterset_class = EmpresaFilter
    lookup_field = "id"

    def get_serializer_class(self):
        if self.action == "create":
            return EmpresaCreateSerializer
        return EmpresaSerializer

    def perform_create(self, serializer):
        with transaction.atomic():
            empresa = serializer.save()
            emit_tenant_created(empresa)

    def perform_update(self, serializer):
        instancia = self.get_object()
        antes = {f: getattr(instancia, f, None) for f in _TRACKED_FIELDS_TENANT_UPDATED}
        with transaction.atomic():
            empresa = serializer.save()
            cambios = [
                {"campo": f, "anterior": antes[f], "nuevo": getattr(empresa, f, None)}
                for f in _TRACKED_FIELDS_TENANT_UPDATED
                if antes[f] != getattr(empresa, f, None)
            ]
            if cambios:
                emit_tenant_updated(empresa, cambios)

    def perform_destroy(self, instance):
        with transaction.atomic():
            instance.activa = False
            instance.save(update_fields=["activa", "updated_at"])
            emit_tenant_updated(
                instance,
                [{"campo": "activa", "anterior": True, "nuevo": False}],
            )


@extend_schema_view(
    list=extend_schema(tags=["empresas"], summary="Listar dominios de empresa"),
    retrieve=extend_schema(tags=["empresas"], summary="Detalle de dominio"),
    create=extend_schema(tags=["empresas"], summary="Asociar dominio a empresa"),
    partial_update=extend_schema(tags=["empresas"], summary="Actualizar dominio"),
    destroy=extend_schema(tags=["empresas"], summary="Eliminar dominio"),
)
class EmpresaDomainViewSet(viewsets.ModelViewSet):
    queryset = EmpresaDomain.objects.all().order_by("domain")
    serializer_class = EmpresaDomainSerializer
    permission_classes = [IsAuthenticatedJWT]
    pagination_class = StandardPagination
    filterset_fields = ["tenant", "is_primary"]
    lookup_field = "id"
