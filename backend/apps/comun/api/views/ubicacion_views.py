"""
ViewSets para Departamento y Municipio.

- Lectura (list/retrieve): cualquier usuario autenticado
- Escritura (create/update/destroy): solo superadministrador
"""
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.comun.models import Departamento, Municipio
from apps.comun.permissions import IsSuperAdmin
from apps.comun.api.serializers.ubicacion_serializers import (
    DepartamentoSerializer,
    DepartamentoConMunicipiosSerializer,
    MunicipioSerializer,
)


class DepartamentoViewSet(viewsets.ModelViewSet):
    """
    CRUD de departamentos de Colombia.
    - GET (list/retrieve): Autenticado
    - POST/PUT/PATCH/DELETE: Superadministrador
    """
    serializer_class = DepartamentoSerializer

    def get_queryset(self):
        qs = Departamento.objects.all()
        if self.action in ('list',):
            qs = qs.filter(activo=True)
        return qs

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'con_municipios'):
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), IsSuperAdmin()]

    @action(detail=True, methods=['get'], url_path='municipios')
    def con_municipios(self, request, pk=None):
        """GET /departamentos/{id}/municipios/ — municipios activos del departamento."""
        departamento = self.get_object()
        municipios = departamento.municipios.filter(activo=True).order_by('nombre')
        serializer = MunicipioSerializer(municipios, many=True)
        return Response(serializer.data)


class MunicipioViewSet(viewsets.ModelViewSet):
    """
    CRUD de municipios de Colombia.
    - GET (list/retrieve): Autenticado — soporta filtro ?departamento=ID
    - POST/PUT/PATCH/DELETE: Superadministrador
    """
    serializer_class = MunicipioSerializer

    def get_queryset(self):
        qs = Municipio.objects.select_related('departamento')
        if self.action in ('list',):
            qs = qs.filter(activo=True)
        departamento_id = self.request.query_params.get('departamento')
        if departamento_id:
            qs = qs.filter(departamento_id=departamento_id)
        return qs

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticated()]
        return [permissions.IsAuthenticated(), IsSuperAdmin()]
