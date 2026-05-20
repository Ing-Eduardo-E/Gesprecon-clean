from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError, PermissionDenied
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter, SearchFilter

from ..models import PeriodoFacturacion, EstadoPeriodo
from ..serializers.serializers import (
    PeriodoFacturacionSerializer,
    PeriodoFacturacionListSerializer
)
from ..services.preliquidacion_service import PreliquidacionService
from ..services.liquidacion_service import LiquidacionService


class PeriodoFacturacionViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de periodos de facturación.

    Endpoints:
    - list: Listar periodos
    - retrieve: Detalle de periodo
    - create: Crear nuevo periodo
    - update/partial_update: Actualizar periodo
    - delete: Eliminar periodo
    - preliquidar: Generar preliquidaciones masivas
    - liquidar: Liquidar preliquidaciones aprobadas
    - cerrar: Cerrar periodo
    - estadisticas: Obtener stats del periodo
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_fields = ['estado', 'vigencia']
    ordering_fields = ['periodo_consumo_inicio', 'codigo', 'fecha_facturacion']
    ordering = ['-periodo_consumo_inicio']
    search_fields = ['codigo', 'nombre']

    def get_queryset(self):
        """Filtra periodos por empresa del usuario."""
        user_empresa = getattr(self.request.user, 'empresa', None)
        if not user_empresa:
            return PeriodoFacturacion.objects.none()

        return PeriodoFacturacion.objects.filter(
            empresa=user_empresa
        ).select_related('vigencia', 'parametros_facturacion')

    def get_serializer_class(self):
        """Usa serializer ligero para listados."""
        if self.action == 'list':
            return PeriodoFacturacionListSerializer
        return PeriodoFacturacionSerializer

    def perform_create(self, serializer):
        """Asigna empresa del usuario al crear periodo."""
        user_empresa = getattr(self.request.user, 'empresa', None)
        if not user_empresa:
            raise ValidationError('Usuario sin empresa asignada')

        serializer.save(
            empresa=user_empresa,
            created_by=self.request.user
        )

    @action(detail=True, methods=['post'])
    def preliquidar(self, request, pk=None):
        """
        Genera preliquidaciones masivas para el periodo.

        POST /api/comercial/periodos/{id}/preliquidar/

        Returns:
            {
                'success': bool,
                'total': int,
                'exitosos': int,
                'errores': list,
                'monto_total': Decimal
            }
        """
        periodo = self.get_object()

        # Validar estado
        if not periodo.puede_preliquidar:
            return Response({
                'error': f'El periodo no puede preliquidarse. Estado actual: {periodo.get_estado_display()}'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Ejecutar preliquidación
            resultado = periodo.preliquidar(usuario=request.user)

            return Response({
                'success': True,
                'mensaje': f'Preliquidación completada para periodo {periodo.nombre}',
                **resultado
            }, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': f'Error al preliquidar: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def liquidar(self, request, pk=None):
        """
        Liquida preliquidaciones aprobadas del periodo.

        POST /api/comercial/periodos/{id}/liquidar/
        Body (opcional):
            {
                "factura_ids": [1, 2, 3]  // Si no se envía, liquida todas
            }

        Returns:
            {
                'success': bool,
                'total': int,
                'exitosos': int,
                'errores': list,
                'monto_total': Decimal
            }
        """
        periodo = self.get_object()

        # Validar estado
        if not periodo.puede_liquidar:
            return Response({
                'error': f'El periodo no puede liquidarse. Estado actual: {periodo.get_estado_display()}'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Obtener IDs de facturas (opcional)
        factura_ids = request.data.get('factura_ids', None)

        try:
            # Ejecutar liquidación
            resultado = periodo.liquidar_masivo(
                usuario=request.user,
                factura_ids=factura_ids
            )

            return Response({
                'success': True,
                'mensaje': f'Liquidación completada para periodo {periodo.nombre}',
                **resultado
            }, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': f'Error al liquidar: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def cerrar(self, request, pk=None):
        """
        Cierra el periodo de facturación.

        POST /api/comercial/periodos/{id}/cerrar/

        No permite más modificaciones después del cierre.
        """
        periodo = self.get_object()

        try:
            periodo.cerrar(usuario=request.user)

            return Response({
                'success': True,
                'mensaje': f'Periodo {periodo.nombre} cerrado exitosamente'
            }, status=status.HTTP_200_OK)

        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def estadisticas(self, request, pk=None):
        """
        Obtiene estadísticas detalladas del periodo.

        GET /api/comercial/periodos/{id}/estadisticas/

        Returns:
            Consolidado con facturación, consumo, recaudo, etc.
        """
        periodo = self.get_object()

        from ..services.historial_service import HistorialService
        service = HistorialService(periodo.empresa)

        consolidado = service.obtener_consolidado_periodo(periodo)

        return Response(consolidado, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def validar_preliquidaciones(self, request, pk=None):
        """
        Valida preliquidaciones antes de liquidar.

        GET /api/comercial/periodos/{id}/validar_preliquidaciones/

        Returns:
            {
                'valido': bool,
                'errores': list,
                'advertencias': list
            }
        """
        periodo = self.get_object()

        service = LiquidacionService(periodo, request.user)
        resultado = service.validar_preliquidaciones()

        return Response(resultado, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def recientes(self, request):
        """
        Obtiene los periodos más recientes.

        GET /api/comercial/periodos/recientes/?limit=6

        Returns lista de periodos ordenados por fecha descendente.
        """
        limit = int(request.query_params.get('limit', 6))

        from ..services.historial_service import HistorialService
        user_empresa = getattr(request.user, 'empresa', None)
        service = HistorialService(user_empresa)

        periodos = service.obtener_periodos_recientes(num_periodos=limit)
        serializer = PeriodoFacturacionListSerializer(periodos, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)
