"""ViewSets de catálogo DANE."""

from __future__ import annotations

from django_filters import rest_framework as df
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from common.pagination import StandardPagination
from core_platform.auth.permissions import IsAuthenticatedJWTOrReadOnly

from .models import Departamento, Municipio
from .serializers import DepartamentoSerializer, MunicipioSerializer


class MunicipioFilter(df.FilterSet):
    departamento = df.UUIDFilter(field_name="departamento_id")
    departamento_codigo = df.CharFilter(field_name="departamento__codigo_dane")
    q = df.CharFilter(method="filter_q")
    activo = df.BooleanFilter()

    class Meta:
        model = Municipio
        fields = ["departamento", "departamento_codigo", "activo", "q"]

    def filter_q(self, queryset, _name, value):
        return queryset.filter(nombre__icontains=value)


@extend_schema_view(
    list=extend_schema(tags=["ubicaciones"], summary="Listar departamentos DANE"),
    retrieve=extend_schema(tags=["ubicaciones"], summary="Detalle de departamento"),
    create=extend_schema(tags=["ubicaciones"], summary="Crear departamento (admin)"),
    partial_update=extend_schema(tags=["ubicaciones"], summary="Actualizar departamento"),
    destroy=extend_schema(tags=["ubicaciones"], summary="Eliminar departamento"),
)
class DepartamentoViewSet(viewsets.ModelViewSet):
    queryset = Departamento.objects.all().order_by("nombre")
    serializer_class = DepartamentoSerializer
    permission_classes = [IsAuthenticatedJWTOrReadOnly]
    pagination_class = StandardPagination
    filterset_fields = ["activo"]
    lookup_field = "id"


@extend_schema_view(
    list=extend_schema(tags=["ubicaciones"], summary="Listar municipios DANE"),
    retrieve=extend_schema(tags=["ubicaciones"], summary="Detalle de municipio"),
    create=extend_schema(tags=["ubicaciones"], summary="Crear municipio (admin)"),
    partial_update=extend_schema(tags=["ubicaciones"], summary="Actualizar municipio"),
    destroy=extend_schema(tags=["ubicaciones"], summary="Eliminar municipio"),
)
class MunicipioViewSet(viewsets.ModelViewSet):
    queryset = Municipio.objects.select_related("departamento").order_by("nombre")
    serializer_class = MunicipioSerializer
    permission_classes = [IsAuthenticatedJWTOrReadOnly]
    pagination_class = StandardPagination
    filterset_class = MunicipioFilter
    lookup_field = "id"
