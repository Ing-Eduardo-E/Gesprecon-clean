"""
ViewSet para Disponibilidad de Caja EICE
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.comun.permissions import HasPermiso

from apps.presupuestal.models import DisponibilidadCajaEICE
from apps.presupuestal.presentation.serializers.eice import (
    DisponibilidadCajaListSerializer,
    DisponibilidadCajaDetailSerializer,
    DisponibilidadCajaCreateSerializer,
)


class DisponibilidadCajaViewSet(viewsets.ModelViewSet):
    """
    CRUD + aprobación para Disponibilidad de Caja EICE.

    Endpoints:
    - GET    /api/presupuestal/eice/disponibilidad-caja/
    - POST   /api/presupuestal/eice/disponibilidad-caja/
    - GET    /api/presupuestal/eice/disponibilidad-caja/{id}/
    - PATCH  /api/presupuestal/eice/disponibilidad-caja/{id}/
    - DELETE /api/presupuestal/eice/disponibilidad-caja/{id}/
    - POST   /api/presupuestal/eice/disponibilidad-caja/{id}/aprobar/
    """
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
        elif self.action in ['create']:
            return [IsAuthenticated(), HasPermiso('presupuesto.crear')]
        elif self.action in ['update', 'partial_update']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        elif self.action in ['aprobar']:
            return [IsAuthenticated(), HasPermiso('presupuesto.aprobar')]
        elif self.action in ['destroy']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        return [IsAuthenticated()]

    def get_queryset(self):
        return DisponibilidadCajaEICE.objects.filter(
            empresa=self.request.user.empresa,
        ).select_related('vigencia', 'empresa', 'created_by')

    def get_serializer_class(self):
        if self.action == 'list':
            return DisponibilidadCajaListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return DisponibilidadCajaCreateSerializer
        return DisponibilidadCajaDetailSerializer

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.aprobado:
            return Response(
                {'detail': 'No se puede eliminar una disponibilidad aprobada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        instance = self.get_object()
        if instance.aprobado:
            return Response(
                {'detail': 'La disponibilidad ya está aprobada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.aprobado = True
        instance.save(update_fields=['aprobado', 'updated_at'])
        serializer = DisponibilidadCajaDetailSerializer(instance)
        return Response(serializer.data)
