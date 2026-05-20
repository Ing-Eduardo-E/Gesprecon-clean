"""
ViewSet para Excedentes Financieros EICE
"""
from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from apps.comun.permissions import HasPermiso

from apps.presupuestal.models import (
    ExcedenteFinancieroEICE,
    DistribucionExcedente,
    EstadoExcedente,
)
from apps.presupuestal.presentation.serializers.eice import (
    ExcedenteFinancieroListSerializer,
    ExcedenteFinancieroDetailSerializer,
    ExcedenteFinancieroCreateSerializer,
    DistribuirExcedenteSerializer,
)


class ExcedenteFinancieroViewSet(viewsets.ModelViewSet):
    """
    CRUD + acciones para Excedentes Financieros EICE.

    Endpoints:
    - GET    /api/presupuestal/eice/excedentes/
    - POST   /api/presupuestal/eice/excedentes/
    - GET    /api/presupuestal/eice/excedentes/{id}/
    - PATCH  /api/presupuestal/eice/excedentes/{id}/
    - DELETE /api/presupuestal/eice/excedentes/{id}/
    - POST   /api/presupuestal/eice/excedentes/{id}/calcular/
    - POST   /api/presupuestal/eice/excedentes/{id}/aprobar/
    - POST   /api/presupuestal/eice/excedentes/{id}/distribuir/
    """
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
        elif self.action in ['create']:
            return [IsAuthenticated(), HasPermiso('presupuesto.crear')]
        elif self.action in ['update', 'partial_update', 'calcular']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        elif self.action in ['aprobar', 'distribuir']:
            return [IsAuthenticated(), HasPermiso('presupuesto.aprobar')]
        elif self.action in ['destroy']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        return [IsAuthenticated()]

    def get_queryset(self):
        return ExcedenteFinancieroEICE.objects.filter(
            empresa=self.request.user.empresa,
        ).select_related('vigencia', 'empresa').prefetch_related('distribuciones')

    def get_serializer_class(self):
        if self.action == 'list':
            return ExcedenteFinancieroListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return ExcedenteFinancieroCreateSerializer
        elif self.action == 'distribuir':
            return DistribuirExcedenteSerializer
        return ExcedenteFinancieroDetailSerializer

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.estado != EstadoExcedente.CALCULADO:
            return Response(
                {'detail': 'Solo se pueden eliminar excedentes en estado CALCULADO.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def calcular(self, request, pk=None):
        """Recalcular excedente bruto y neto."""
        instance = self.get_object()
        if instance.estado not in (EstadoExcedente.CALCULADO,):
            return Response(
                {'detail': 'Solo se puede recalcular en estado CALCULADO.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.calcular()
        serializer = ExcedenteFinancieroDetailSerializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """Aprobar excedente (requiere número de acta de junta)."""
        instance = self.get_object()
        if instance.estado != EstadoExcedente.CALCULADO:
            return Response(
                {'detail': 'Solo se pueden aprobar excedentes en estado CALCULADO.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        numero_acta = request.data.get('numero_acta_junta', '').strip()
        if not numero_acta:
            return Response(
                {'detail': 'Debe indicar el número de acta de junta.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from django.utils import timezone
        instance.estado = EstadoExcedente.APROBADO
        instance.numero_acta_junta = numero_acta
        instance.fecha_aprobacion = timezone.now().date()
        instance.save(update_fields=[
            'estado', 'numero_acta_junta', 'fecha_aprobacion', 'updated_at',
        ])
        serializer = ExcedenteFinancieroDetailSerializer(instance)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def distribuir(self, request, pk=None):
        """Registrar distribución del excedente aprobado."""
        instance = self.get_object()
        if instance.estado != EstadoExcedente.APROBADO:
            return Response(
                {'detail': 'Solo se pueden distribuir excedentes APROBADOS.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = DistribuirExcedenteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        distribuciones_data = serializer.validated_data['distribuciones']

        # Validar que la suma de valores no exceda el excedente neto
        total_valor = sum(d['valor'] for d in distribuciones_data)
        if total_valor > instance.excedente_neto:
            return Response(
                {'detail': f'El total a distribuir ({total_valor}) excede el excedente neto ({instance.excedente_neto}).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            # Eliminar distribuciones previas
            instance.distribuciones.all().delete()

            for dist_data in distribuciones_data:
                DistribucionExcedente.objects.create(
                    excedente=instance,
                    **dist_data,
                )

            instance.estado = EstadoExcedente.DISTRIBUIDO
            instance.save(update_fields=['estado', 'updated_at'])

        serializer = ExcedenteFinancieroDetailSerializer(instance)
        return Response(serializer.data)
