"""ViewSet de CatalogoEntidad."""

from __future__ import annotations

from django_filters import rest_framework as df
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from common.pagination import StandardPagination
from core_platform.auth.permissions import IsAuthenticatedJWTOrReadOnly

from .models import CatalogoEntidad
from .serializers import CatalogoEntidadSerializer


class CatalogoEntidadFilter(df.FilterSet):
    tipo = df.CharFilter(field_name="tipo", lookup_expr="iexact")
    activo = df.BooleanFilter()
    q = df.CharFilter(method="filter_q")

    class Meta:
        model = CatalogoEntidad
        fields = ["tipo", "activo", "q"]

    def filter_q(self, queryset, _name, value):
        return queryset.filter(nombre__icontains=value) | queryset.filter(nit__icontains=value)


@extend_schema_view(
    list=extend_schema(tags=["catalogos"], summary="Listar entidades de catálogo"),
    retrieve=extend_schema(tags=["catalogos"], summary="Detalle de entidad"),
    create=extend_schema(tags=["catalogos"], summary="Crear entidad"),
    partial_update=extend_schema(tags=["catalogos"], summary="Actualizar entidad"),
    destroy=extend_schema(tags=["catalogos"], summary="Eliminar entidad"),
)
class CatalogoEntidadViewSet(viewsets.ModelViewSet):
    queryset = CatalogoEntidad.objects.all().order_by("tipo", "nombre")
    serializer_class = CatalogoEntidadSerializer
    permission_classes = [IsAuthenticatedJWTOrReadOnly]
    pagination_class = StandardPagination
    filterset_class = CatalogoEntidadFilter
    lookup_field = "id"
