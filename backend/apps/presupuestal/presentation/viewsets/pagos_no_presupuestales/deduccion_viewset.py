from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from django.db.models import Sum

from apps.presupuestal.infrastructure.models.pagos_no_presupuestales.deduccion_model import (
    DeduccionPresupuestal,
)
from apps.presupuestal.domain.value_objects.estados_pago_no_presupuestal import (
    EstadoDeduccion,
)
from apps.presupuestal.presentation.serializers.pagos_no_presupuestales.deduccion_serializer import (
    DeduccionListSerializer,
    DeduccionDetailSerializer,
)
from apps.comun.utils.empresa_context import get_user_empresa


class DeduccionViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar Deducciones Presupuestales.

    Permite consultar las retenciones/deducciones generadas por los
    Pagos Presupuestales (PP) y agruparlas para generar Órdenes de Pago
    No Presupuestal.
    """

    queryset = DeduccionPresupuestal.objects.all()
    serializer_class = DeduccionListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = [
        'tipo_deduccion', 'estado', 'beneficiario_destino_id',
        'pago_origen_id', 'vigencia_id',
    ]
    search_fields = ['concepto', 'pago_origen__numero_pp']
    ordering_fields = ['fecha_causacion', 'valor', 'created_at']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        return (
            self.queryset
            .filter(empresa=empresa)
            .select_related(
                'pago_origen',
                'obligacion_origen',
                'beneficiario_destino',
                'pago_no_presupuestal',
                'vigencia',
            )
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return DeduccionDetailSerializer
        return DeduccionListSerializer

    @action(detail=False, methods=['post'], url_path='acumular')
    @transaction.atomic
    def acumular(self, request):
        """
        Agrupa deducciones CAUSADAS por tipo y beneficiario para crear
        una Orden de Pago No Presupuestal.

        Body:
        {
            "deduccion_ids": [1, 2, 3],
            "medio_pago": "TRANSFERENCIA",
            "cuenta_bancaria_destino": "...",
            "banco_destino": "...",
            "observaciones": "..."
        }
        """
        from apps.presupuestal.presentation.serializers.pagos_no_presupuestales.orden_pago_serializer import (
            OrdenPagoNPCreateSerializer,
        )
        from apps.presupuestal.infrastructure.models.pagos_no_presupuestales.orden_pago_no_presupuestal_model import (
            OrdenPagoNoPresupuestal,
        )

        serializer = OrdenPagoNPCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Obtener deducciones válidas
        deducciones = DeduccionPresupuestal.objects.filter(
            id__in=data['deduccion_ids'],
            empresa=empresa,
            estado=EstadoDeduccion.CAUSADA,
        )

        if not deducciones.exists():
            return Response(
                {'error': 'No se encontraron deducciones CAUSADAS con los IDs proporcionados.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar que todas sean del mismo tipo y beneficiario destino
        tipos = deducciones.values_list('tipo_deduccion', flat=True).distinct()
        if tipos.count() > 1:
            return Response(
                {'error': 'Todas las deducciones deben ser del mismo tipo.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        beneficiarios = deducciones.values_list('beneficiario_destino_id', flat=True).distinct()
        if beneficiarios.count() > 1:
            return Response(
                {'error': 'Todas las deducciones deben tener el mismo beneficiario destino.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar misma vigencia
        vigencias = deducciones.values_list('vigencia_id', flat=True).distinct()
        if vigencias.count() > 1:
            return Response(
                {'error': 'Todas las deducciones deben pertenecer a la misma vigencia.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valor_total = deducciones.aggregate(total=Sum('valor'))['total']

        # Crear la orden
        orden = OrdenPagoNoPresupuestal(
            empresa=empresa,
            vigencia_id=vigencias.first(),
            fecha_orden=deducciones.first().fecha_causacion,
            beneficiario_id=beneficiarios.first(),
            tipo_deduccion=tipos.first(),
            valor_total=valor_total,
            medio_pago=data.get('medio_pago', 'TRANSFERENCIA'),
            cuenta_bancaria_destino=data.get('cuenta_bancaria_destino', ''),
            banco_destino=data.get('banco_destino', ''),
            observaciones=data.get('observaciones', ''),
            elaborado_por=request.user,
        )
        orden.save()

        # Vincular deducciones y cambiar estado
        deducciones.update(
            estado=EstadoDeduccion.ACUMULADA,
            pago_no_presupuestal=orden,
        )

        from apps.presupuestal.presentation.serializers.pagos_no_presupuestales.orden_pago_serializer import (
            OrdenPagoNPDetailSerializer,
        )
        return Response(
            OrdenPagoNPDetailSerializer(orden).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['get'], url_path='resumen-pendientes')
    def resumen_pendientes(self, request):
        """
        Resumen de deducciones CAUSADAS agrupadas por tipo y beneficiario.
        Útil para el frontend para mostrar qué se puede acumular.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from django.db.models import Count

        resumen = (
            DeduccionPresupuestal.objects
            .filter(empresa=empresa, estado=EstadoDeduccion.CAUSADA)
            .values(
                'tipo_deduccion',
                'beneficiario_destino_id',
                'beneficiario_destino__nombre_completo',
            )
            .annotate(
                cantidad=Count('id'),
                total=Sum('valor'),
            )
            .order_by('tipo_deduccion', 'beneficiario_destino__nombre_completo')
        )

        return Response(list(resumen))
