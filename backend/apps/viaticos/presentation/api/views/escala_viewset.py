"""
ViewSet: EscalaViaticosViewSet

CRUD para escalas de viáticos (configuración por entidad/vigencia).
"""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from ....infrastructure.models.escala_viaticos import EscalaViaticos
from ...serializers.escala_serializers import (
    EscalaViaticosSerializer,
    EscalaViaticosCreateSerializer,
)


class EscalaViaticosViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de Escalas de Viáticos."""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        empresa = self.request.user.empresa
        return EscalaViaticos.objects.filter(
            empresa=empresa
        ).prefetch_related('rangos')

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return EscalaViaticosCreateSerializer
        return EscalaViaticosSerializer
