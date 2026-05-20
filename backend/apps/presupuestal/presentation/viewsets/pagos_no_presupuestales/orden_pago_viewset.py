from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from django.db.models import Sum, Count
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.pagos_no_presupuestales.orden_pago_no_presupuestal_model import (
    OrdenPagoNoPresupuestal,
)
from apps.presupuestal.domain.value_objects.estados_pago_no_presupuestal import (
    EstadoPagoNoPresupuestal,
    TipoDeduccion,
)
from apps.presupuestal.presentation.serializers.pagos_no_presupuestales.orden_pago_serializer import (
    OrdenPagoNPListSerializer,
    OrdenPagoNPDetailSerializer,
    PagarOrdenSerializer,
)
from apps.comun.utils.empresa_context import get_user_empresa


class OrdenPagoNPViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar Órdenes de Pago No Presupuestal (PPNP).

    Endpoints:
    - LIST/RETRIEVE: Consultar órdenes
    - pagar: Confirmar pago de una orden
    - anular: Anular una orden
    - resumen: Resumen por tipo de deducción y estado
    """

    queryset = OrdenPagoNoPresupuestal.objects.all()
    serializer_class = OrdenPagoNPListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'estado', 'tipo_deduccion', 'beneficiario_id',
        'vigencia_id', 'medio_pago',
    ]
    search_fields = ['numero_orden', 'beneficiario__nombre_completo', 'observaciones']
    ordering_fields = ['numero_orden', 'fecha_orden', 'valor_total', 'created_at']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        return (
            self.queryset
            .filter(empresa=empresa)
            .select_related('beneficiario', 'elaborado_por', 'pagado_por', 'vigencia')
            .prefetch_related('deducciones')
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return OrdenPagoNPDetailSerializer
        return OrdenPagoNPListSerializer

    @action(detail=True, methods=['post'], url_path='pagar')
    @transaction.atomic
    def pagar(self, request, pk=None):
        """Confirmar el pago de una orden PENDIENTE."""
        orden = self.get_object()
        serializer = PagarOrdenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            orden.pagar(
                usuario=request.user,
                numero_comprobante=serializer.validated_data.get('numero_comprobante', ''),
            )
        except ValidationError as e:
            return Response(
                {'error': str(e.message)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(OrdenPagoNPDetailSerializer(orden).data)

    @action(detail=True, methods=['post'], url_path='anular')
    @transaction.atomic
    def anular(self, request, pk=None):
        """Anular una orden, revirtiendo deducciones a CAUSADA."""
        orden = self.get_object()
        justificacion = request.data.get('justificacion', '')

        try:
            orden.anular(usuario=request.user, justificacion=justificacion)
        except ValidationError as e:
            return Response(
                {'error': str(e.message)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(OrdenPagoNPDetailSerializer(orden).data)

    @action(detail=False, methods=['get'], url_path='resumen')
    def resumen(self, request):
        """
        Resumen de Órdenes de Pago No Presupuestal por tipo de deducción.
        Retorna totales agrupados por tipo y estado.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        vigencia_id = request.query_params.get('vigencia_id')
        qs = OrdenPagoNoPresupuestal.objects.filter(empresa=empresa)
        if vigencia_id:
            qs = qs.filter(vigencia_id=vigencia_id)

        resumen = (
            qs.values('tipo_deduccion', 'estado')
            .annotate(
                cantidad=Count('id'),
                total=Sum('valor_total'),
            )
            .order_by('tipo_deduccion', 'estado')
        )

        return Response(list(resumen))
