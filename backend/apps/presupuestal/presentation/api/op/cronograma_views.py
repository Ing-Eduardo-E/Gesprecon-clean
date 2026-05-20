"""
ViewSet para gestión de cronogramas de pago de OPs

Este módulo proporciona los endpoints REST para:
- Heredar cronogramas desde RP
- Consultar cuotas de una OP
- Obtener resúmenes estadísticos
- Marcar cuotas como pagadas
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from django.db.models import Sum, Q, Count
from django.db import transaction
from decimal import Decimal

from apps.presupuestal.infrastructure.models.op.cronograma_op_model import (
    CronogramaPagoOP,
    EstadoCuotaOP
)
from apps.presupuestal.presentation.serializers.op.cronograma_op_serializers import (
    CronogramaPagoOPSerializer,
    CronogramaPagoOPListSerializer,
    HeredarCronogramaSerializer,
    ResumenCronogramaOPSerializer,
    MarcarCuotaPagadaSerializer,
    ActualizarEstadoCuotaSerializer,
)
from apps.presupuestal.application.use_cases.obligaciones.heredar_cronograma_use_case import (
    HeredarCronogramaRPaOPUseCase
)
from apps.presupuestal.application.dtos.cronograma_herencia_dto import HeredarCronogramaInputDTO
from apps.presupuestal.infrastructure.repositories.cronograma_op_repository import (
    CronogramaPagoOPRepository
)
from apps.comun.utils.empresa_context import get_user_empresa


class CronogramaPagoOPViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para gestionar cronogramas de pago heredados en OPs

    Endpoints principales:
    - GET /api/ops/cronogramas/ - Listar todas las cuotas
    - GET /api/ops/cronogramas/{id}/ - Detalle de una cuota
    - POST /api/ops/cronogramas/heredar/ - Heredar cronograma desde RP
    - GET /api/ops/cronogramas/por_op/{op_id}/ - Cuotas de una OP específica
    - GET /api/ops/cronogramas/resumen/{op_id}/ - Resumen estadístico
    - POST /api/ops/cronogramas/{id}/marcar_pagada/ - Marcar cuota como pagada
    """

    queryset = CronogramaPagoOP.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['op', 'estado', 'numero_cuota']
    search_fields = ['descripcion', 'op__numero_op']
    ordering_fields = ['numero_cuota', 'fecha_pago_programada', 'valor_cuota']
    ordering = ['numero_cuota']

    def get_serializer_class(self):
        """Selecciona el serializer según la acción"""
        if self.action == 'list':
            return CronogramaPagoOPListSerializer
        return CronogramaPagoOPSerializer

    def get_queryset(self):
        """
        Filtrar por empresa del usuario y optimizar queries

        Aplica select_related para evitar N+1 queries.
        """
        empresa = get_user_empresa(self.request)
        return super().get_queryset().filter(
            op__empresa=empresa
        ).select_related(
            'op',
            'cuota_origen_rp',
            'cuota_origen_rp__rp'
        )

    @action(detail=False, methods=['post'], url_path='heredar')
    def heredar(self, request):
        """
        Heredar cronograma desde RP a OP

        POST /api/ops/cronogramas/heredar/

        Body:
        {
            "rp_id": 1,
            "op_id": 1,
            "heredar_fechas": true,
            "heredar_valores": true,
            "heredar_descripciones": true,
            "heredar_configuracion_dias": true,
            "validar_suma_valores": true
        }

        Response:
        {
            "success": true,
            "message": "Cronograma heredado exitosamente: 12 cuotas",
            "data": {
                "op_id": 1,
                "total_cuotas": 12,
                "valor_total": "12000000.00",
                "cuotas": [...]
            },
            "advertencias": []
        }
        """
        serializer = HeredarCronogramaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Crear DTO de entrada
        input_dto = HeredarCronogramaInputDTO(
            rp_id=serializer.validated_data['rp_id'],
            op_id=serializer.validated_data['op_id'],
            usuario_id=request.user.id,
            configuracion={
                'heredar_fechas': serializer.validated_data.get('heredar_fechas', True),
                'heredar_valores': serializer.validated_data.get('heredar_valores', True),
                'heredar_descripciones': serializer.validated_data.get('heredar_descripciones', True),
                'heredar_configuracion_dias': serializer.validated_data.get('heredar_configuracion_dias', True),
                'validar_suma_valores': serializer.validated_data.get('validar_suma_valores', True),
            }
        )

        # Ejecutar use case
        try:
            repository = CronogramaPagoOPRepository()
            use_case = HeredarCronogramaRPaOPUseCase(repository)
            resultado = use_case.ejecutar(input_dto)

            return Response({
                'success': resultado.exito,
                'message': resultado.mensaje,
                'data': {
                    'op_id': resultado.op_id,
                    'total_cuotas': resultado.total_cuotas,
                    'valor_total': str(resultado.valor_total),
                    'cuotas': [
                        {
                            'numero_cuota': cuota.numero_cuota,
                            'valor_cuota': str(cuota.valor_cuota),
                            'porcentaje_cuota': str(cuota.porcentaje_cuota),
                            'fecha_pago_programada': cuota.fecha_pago_programada.isoformat(),
                            'descripcion': cuota.descripcion,
                            'cuota_origen_id': cuota.cuota_origen_id,
                        }
                        for cuota in resultado.cuotas_heredadas
                    ]
                },
                'advertencias': resultado.advertencias
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al heredar cronograma: {str(e)}',
                'errors': [str(e)]
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'], url_path='por_op/(?P<op_id>[^/.]+)')
    def por_op(self, request, op_id=None):
        """
        Obtener todas las cuotas de una OP

        GET /api/ops/cronogramas/por_op/{op_id}/

        Response:
        {
            "success": true,
            "data": [...],
            "total": 12
        }
        """
        empresa = get_user_empresa(request)
        cuotas = self.get_queryset().filter(
            op_id=op_id,
            op__empresa=empresa
        ).order_by('numero_cuota')

        serializer = self.get_serializer(cuotas, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'total': cuotas.count()
        })

    @action(detail=False, methods=['get'], url_path='resumen/(?P<op_id>[^/.]+)')
    def resumen(self, request, op_id=None):
        """
        Obtener resumen estadístico del cronograma de una OP

        GET /api/ops/cronogramas/resumen/{op_id}/

        Response:
        {
            "success": true,
            "data": {
                "total_cuotas": 12,
                "cuotas_pendientes": 8,
                "cuotas_pagadas": 4,
                "cuotas_vencidas": 0,
                "valor_total": "12000000.00",
                "valor_pagado": "4000000.00",
                "valor_pendiente": "8000000.00",
                "proxima_cuota_fecha": "2025-02-15",
                "proxima_cuota_valor": "1000000.00",
                "porcentaje_ejecutado": "33.33"
            }
        }
        """
        empresa = get_user_empresa(request)
        cuotas = self.get_queryset().filter(
            op_id=op_id,
            op__empresa=empresa
        )

        if not cuotas.exists():
            return Response({
                'success': False,
                'message': 'No se encontró cronograma para esta OP'
            }, status=status.HTTP_404_NOT_FOUND)

        # Calcular estadísticas
        total_cuotas = cuotas.count()
        cuotas_pendientes = cuotas.filter(estado=EstadoCuotaOP.PENDIENTE).count()
        cuotas_pagadas = cuotas.filter(estado=EstadoCuotaOP.PAGADA).count()
        cuotas_vencidas = cuotas.filter(estado=EstadoCuotaOP.VENCIDA).count()
        cuotas_anuladas = cuotas.filter(estado=EstadoCuotaOP.ANULADA).count()

        # Valores totales
        valor_total = cuotas.aggregate(total=Sum('valor_cuota'))['total'] or Decimal('0.00')
        valor_pagado = cuotas.filter(estado=EstadoCuotaOP.PAGADA).aggregate(
            total=Sum('valor_cuota')
        )['total'] or Decimal('0.00')
        valor_pendiente = cuotas.filter(estado=EstadoCuotaOP.PENDIENTE).aggregate(
            total=Sum('valor_cuota')
        )['total'] or Decimal('0.00')
        valor_vencido = cuotas.filter(estado=EstadoCuotaOP.VENCIDA).aggregate(
            total=Sum('valor_cuota')
        )['total'] or Decimal('0.00')

        # Próxima cuota
        proxima_cuota = cuotas.filter(
            estado=EstadoCuotaOP.PENDIENTE
        ).order_by('fecha_pago_programada').first()

        # Calcular porcentaje ejecutado
        porcentaje_ejecutado = Decimal('0.00')
        if total_cuotas > 0:
            porcentaje_ejecutado = (Decimal(cuotas_pagadas) / Decimal(total_cuotas)) * Decimal('100')
            porcentaje_ejecutado = porcentaje_ejecutado.quantize(Decimal('0.01'))

        resumen_data = {
            'total_cuotas': total_cuotas,
            'cuotas_pendientes': cuotas_pendientes,
            'cuotas_pagadas': cuotas_pagadas,
            'cuotas_vencidas': cuotas_vencidas,
            'cuotas_anuladas': cuotas_anuladas,
            'valor_total': valor_total,
            'valor_pagado': valor_pagado,
            'valor_pendiente': valor_pendiente,
            'valor_vencido': valor_vencido,
            'proxima_cuota_fecha': proxima_cuota.fecha_pago_programada if proxima_cuota else None,
            'proxima_cuota_valor': proxima_cuota.valor_cuota if proxima_cuota else None,
            'proxima_cuota_numero': proxima_cuota.numero_cuota if proxima_cuota else None,
            'porcentaje_ejecutado': porcentaje_ejecutado,
        }

        serializer = ResumenCronogramaOPSerializer(data=resumen_data)
        serializer.is_valid()

        return Response({
            'success': True,
            'data': serializer.data
        })

    @action(detail=True, methods=['post'], url_path='marcar-pagada')
    @transaction.atomic
    def marcar_pagada(self, request, pk=None):
        """
        Marcar una cuota como pagada

        POST /api/ops/cronogramas/{id}/marcar-pagada/

        Body:
        {
            "fecha_pago": "2025-01-15",  // Opcional, hoy si no se especifica
            "observaciones": "Pago realizado"  // Opcional
        }

        Response:
        {
            "success": true,
            "message": "Cuota marcada como pagada",
            "data": {...}
        }
        """
        cuota = self.get_object()
        serializer = MarcarCuotaPagadaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            fecha_pago = serializer.validated_data.get('fecha_pago')
            cuota.marcar_pagada(fecha_pago=fecha_pago)

            return Response({
                'success': True,
                'message': f'Cuota {cuota.numero_cuota} marcada como pagada',
                'data': CronogramaPagoOPSerializer(cuota).data
            })

        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al marcar cuota como pagada: {str(e)}',
                'errors': [str(e)]
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='actualizar-estado')
    @transaction.atomic
    def actualizar_estado(self, request, pk=None):
        """
        Actualizar el estado de una cuota

        POST /api/ops/cronogramas/{id}/actualizar-estado/

        Body:
        {
            "nuevo_estado": "VENCIDA",
            "motivo": "Fecha de pago superada"
        }
        """
        cuota = self.get_object()
        serializer = ActualizarEstadoCuotaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        nuevo_estado = serializer.validated_data['nuevo_estado']
        motivo = serializer.validated_data.get('motivo', '')

        try:
            # Validar transición de estado
            if cuota.estado == EstadoCuotaOP.PAGADA:
                return Response({
                    'success': False,
                    'message': 'No se puede cambiar el estado de una cuota ya pagada'
                }, status=status.HTTP_400_BAD_REQUEST)

            cuota.estado = nuevo_estado
            cuota.save()

            return Response({
                'success': True,
                'message': f'Estado de cuota {cuota.numero_cuota} actualizado a {nuevo_estado}',
                'data': CronogramaPagoOPSerializer(cuota).data
            })

        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al actualizar estado: {str(e)}',
                'errors': [str(e)]
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        Estadísticas generales de cronogramas

        GET /api/ops/cronogramas/estadisticas/

        Response:
        {
            "total_ops_con_cronograma": 45,
            "total_cuotas": 540,
            "cuotas_por_estado": {...},
            "valor_total_cronogramas": "540000000.00"
        }
        """
        empresa = get_user_empresa(request)
        cuotas = self.get_queryset().filter(op__empresa=empresa)

        # Contar OPs únicas con cronograma
        ops_con_cronograma = cuotas.values('op').distinct().count()

        # Estadísticas por estado
        por_estado = cuotas.values('estado').annotate(
            count=Count('id'),
            total_valor=Sum('valor_cuota')
        )

        # Valor total
        valor_total = cuotas.aggregate(total=Sum('valor_cuota'))['total'] or Decimal('0.00')

        return Response({
            'success': True,
            'data': {
                'total_ops_con_cronograma': ops_con_cronograma,
                'total_cuotas': cuotas.count(),
                'cuotas_por_estado': {
                    item['estado']: {
                        'count': item['count'],
                        'total_valor': str(item['total_valor'] or Decimal('0.00'))
                    }
                    for item in por_estado
                },
                'valor_total_cronogramas': str(valor_total)
            }
        })
