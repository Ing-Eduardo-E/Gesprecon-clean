"""
ViewSet REST para ResponsableSistema — Etapa E4 backend.

Multi-tenant estricto: `get_queryset` filtra siempre por `empresa=request.user.empresa`.
Endpoints adicionales:
- `GET /api/configuracion/responsables-sistema/activos/` — sólo activos.
- `GET /api/configuracion/responsables-sistema/firmantes/?tipo_documento=CDP` — preview de firmantes.
- `GET /api/configuracion/responsables-sistema/opciones/` — catálogos para formularios.
"""
from __future__ import annotations

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.configuracion.firmantes_service import obtener_firmantes
from apps.configuracion.models import (
    ResponsableSistema,
    RolEnDocumento,
    TipoDocumentoFirmable,
    TipoResponsable,
    TipoVinculo,
)
from .responsables_serializers import (
    ResponsableSistemaCreateUpdateSerializer,
    ResponsableSistemaDetailSerializer,
    ResponsableSistemaListSerializer,
)


class ResponsableSistemaViewSet(viewsets.ModelViewSet):
    """CRUD de Responsables del Sistema (modelo nuevo, Etapa E4)."""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        empresa = getattr(user, 'empresa', None)
        if empresa is None:
            return ResponsableSistema.objects.none()
        return (
            ResponsableSistema.objects
            .filter(empresa=empresa)
            .select_related('beneficiario')
            .prefetch_related('roles_documento')
        )

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return ResponsableSistemaCreateUpdateSerializer
        if self.action == 'retrieve':
            return ResponsableSistemaDetailSerializer
        return ResponsableSistemaListSerializer

    def perform_create(self, serializer):
        serializer.save(empresa=self.request.user.empresa)

    @action(detail=False, methods=['get'])
    def activos(self, request):
        """Devuelve sólo responsables activos. Acepta `?tipo_documento=CDP`."""
        tipo_documento = request.query_params.get('tipo_documento') or None
        qs = ResponsableSistema.objects.activos_de(
            empresa=request.user.empresa,
            tipo_documento=tipo_documento,
        )
        ser = ResponsableSistemaListSerializer(qs, many=True)
        return Response(ser.data)

    @action(detail=False, methods=['get'])
    def firmantes(self, request):
        """Preview de la lista `[{nombre, cargo}, ...]` que verá el PDF.

        Útil para que el frontend pueda mostrar al usuario cómo quedará el
        documento antes de generarlo. Pasa por `firmantes_service` (cache + flag).
        """
        tipo_documento = request.query_params.get('tipo_documento') or None
        try:
            max_firmantes = int(request.query_params.get('max', '3'))
        except (TypeError, ValueError):
            max_firmantes = 3
        max_firmantes = max(1, min(max_firmantes, 10))
        firmantes = obtener_firmantes(
            empresa=request.user.empresa,
            tipo_documento=tipo_documento,
            max_firmantes=max_firmantes,
        )
        return Response({
            'tipo_documento': tipo_documento,
            'firmantes': firmantes,
        })

    @action(detail=False, methods=['get'])
    def opciones(self, request):
        """Catálogos para llenar selects del formulario."""
        return Response({
            'tipos_responsable': [
                {'value': v, 'label': l} for v, l in TipoResponsable.choices
            ],
            'tipos_vinculo': [
                {'value': v, 'label': l} for v, l in TipoVinculo.choices
            ],
            'tipos_documento': [
                {'value': v, 'label': l} for v, l in TipoDocumentoFirmable.choices
            ],
            'roles_documento': [
                {'value': v, 'label': l} for v, l in RolEnDocumento.choices
            ],
        })
