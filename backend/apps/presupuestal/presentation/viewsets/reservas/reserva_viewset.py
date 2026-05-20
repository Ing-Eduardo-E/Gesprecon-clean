"""
ViewSet para Reservas Presupuestales y Cuentas por Pagar
Basado en Art. 89 del Decreto 111 de 1996
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Count, Q
from apps.comun.permissions import HasPermiso
from django.db import transaction
from decimal import Decimal

from apps.presupuestal.infrastructure.models.reservas import (
    ReservaPresupuestal,
    MovimientoReserva,
    TipoReserva,
    EstadoReserva,
    TipoGastoReserva
)
from apps.presupuestal.presentation.serializers.reservas import (
    ReservaPresupuestalListSerializer,
    ReservaPresupuestalDetailSerializer,
    MovimientoReservaSerializer,
    ConstituirReservasSerializer,
    EjecutarReservaSerializer,
    CancelarReservaSerializer,
    ResumenReservasSerializer,
)
from apps.comun.models.vigencia_fiscal import VigenciaFiscal
from apps.presupuestal.infrastructure.models import ActoAdministrativo


class ReservaPresupuestalViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Reservas Presupuestales y Cuentas por Pagar
    
    Endpoints:
    - GET /reservas/ - Listar reservas
    - GET /reservas/{id}/ - Detalle de reserva
    - POST /reservas/constituir/ - Proceso masivo de constitución
    - POST /reservas/{id}/ejecutar/ - Ejecutar (pagar) reserva
    - POST /reservas/{id}/cancelar/ - Cancelar reserva
    - POST /reservas/{id}/fenecer/ - Fenecer reserva vencida
    - GET /reservas/resumen/ - Resumen por vigencia
    - POST /reservas/fenecer-vencidas/ - Proceso masivo de fenecimiento
    """
    
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'resumen']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
        elif self.action in ['create', 'constituir']:
            return [IsAuthenticated(), HasPermiso('presupuesto.crear')]
        elif self.action in ['update', 'partial_update', 'ejecutar', 'cancelar', 'fenecer', 'fenecer_vencidas']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        elif self.action in ['destroy']:
            return [IsAuthenticated(), HasPermiso('presupuesto.aprobar')]
        return [IsAuthenticated()]
    
    def get_queryset(self):
        """Filtra por empresa del usuario"""
        user = self.request.user
        queryset = ReservaPresupuestal.objects.filter(
            empresa=user.empresa
        ).select_related(
            'vigencia_origen',
            'vigencia_ejecucion',
            'rubro',
            'rp_origen',
            'op_origen',
            'created_by',
            'ejecutado_por',
            'cancelado_por'
        ).prefetch_related('movimientos')
        
        # Filtros opcionales
        tipo_reserva = self.request.query_params.get('tipo_reserva')
        if tipo_reserva:
            queryset = queryset.filter(tipo_reserva=tipo_reserva)
        
        estado = self.request.query_params.get('estado')
        if estado:
            queryset = queryset.filter(estado=estado)
        
        vigencia_origen = self.request.query_params.get('vigencia_origen')
        if vigencia_origen:
            queryset = queryset.filter(vigencia_origen__anio=vigencia_origen)
        
        vigencia_ejecucion = self.request.query_params.get('vigencia_ejecucion')
        if vigencia_ejecucion:
            queryset = queryset.filter(vigencia_ejecucion__anio=vigencia_ejecucion)
        
        tipo_gasto = self.request.query_params.get('tipo_gasto')
        if tipo_gasto:
            queryset = queryset.filter(tipo_gasto=tipo_gasto)
        
        # Filtro de vencidas
        vencidas = self.request.query_params.get('vencidas')
        if vencidas == 'true':
            from django.utils import timezone
            queryset = queryset.filter(
                estado__in=[EstadoReserva.CONSTITUIDA, EstadoReserva.EN_EJECUCION],
                fecha_limite_ejecucion__lt=timezone.now().date()
            )
        
        return queryset.order_by('-fecha_constitucion', '-numero_reserva')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ReservaPresupuestalListSerializer
        elif self.action == 'retrieve':
            return ReservaPresupuestalDetailSerializer
        elif self.action == 'constituir':
            return ConstituirReservasSerializer
        elif self.action == 'ejecutar':
            return EjecutarReservaSerializer
        elif self.action == 'cancelar':
            return CancelarReservaSerializer
        return ReservaPresupuestalDetailSerializer
    
    @action(detail=False, methods=['post'])
    def constituir(self, request):
        """
        Proceso masivo de constitución de reservas al cierre de vigencia.
        
        Identifica automáticamente:
        - RPs con saldo pendiente → Reservas Presupuestales
        - OPs causadas con saldo pendiente → Cuentas por Pagar
        """
        serializer = ConstituirReservasSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        
        try:
            vigencia_cierre = VigenciaFiscal.objects.get(
                id=data['vigencia_cierre_id'],
                empresa=request.user.empresa
            )
            vigencia_nueva = VigenciaFiscal.objects.get(
                id=data['vigencia_nueva_id'],
                empresa=request.user.empresa
            )
        except VigenciaFiscal.DoesNotExist:
            return Response(
                {'error': 'Vigencia fiscal no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Validar que la vigencia de cierre sea anterior a la nueva
        if vigencia_cierre.anio >= vigencia_nueva.anio:
            return Response(
                {'error': 'La vigencia de cierre debe ser anterior a la nueva vigencia'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener acto administrativo si se proporcionó
        acto = None
        if data.get('acto_administrativo_id'):
            try:
                acto = ActoAdministrativo.objects.get(
                    id=data['acto_administrativo_id'],
                    empresa=request.user.empresa
                )
            except ActoAdministrativo.DoesNotExist:
                return Response(
                    {'error': 'Acto administrativo no encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
        
        # Validar límites del Art. 78 antes de constituir
        limites = ReservaPresupuestal.validar_limites_reservas(
            empresa=request.user.empresa,
            vigencia_origen=vigencia_cierre
        )
        advertencias_limites = []
        if not limites.get('cumple_limites', True):
            func_info = limites.get('funcionamiento', {})
            inv_info = limites.get('inversion', {})
            if isinstance(func_info, dict) and func_info.get('excede_limite'):
                advertencias_limites.append(
                    f"Las reservas de funcionamiento ya exceden el límite del Art. 78 "
                    f"({func_info.get('porcentaje_utilizado', 0):.1f}% del {func_info.get('porcentaje_limite', 2)}% permitido)"
                )
            if isinstance(inv_info, dict) and inv_info.get('excede_limite'):
                advertencias_limites.append(
                    f"Las reservas de inversión ya exceden el límite del Art. 78 "
                    f"({inv_info.get('porcentaje_utilizado', 0):.1f}% del {inv_info.get('porcentaje_limite', 15)}% permitido)"
                )

        # Ejecutar proceso de constitución
        resultado = ReservaPresupuestal.constituir_reservas_vigencia(
            empresa=request.user.empresa,
            vigencia_cierre=vigencia_cierre,
            vigencia_nueva=vigencia_nueva,
            usuario=request.user,
            acto_administrativo=acto,
            fecha_limite=data.get('fecha_limite')
        )
        
        # Serializar las reservas creadas para la respuesta
        reservas_data = ReservaPresupuestalListSerializer(
            resultado['reservas'], 
            many=True
        ).data if resultado['reservas'] else []
        
        cuentas_data = ReservaPresupuestalListSerializer(
            resultado['cuentas_pagar'], 
            many=True
        ).data if resultado['cuentas_pagar'] else []
        
        # Recalcular límites post-constitución
        limites_post = ReservaPresupuestal.validar_limites_reservas(
            empresa=request.user.empresa,
            vigencia_origen=vigencia_cierre
        )

        return Response({
            'mensaje': 'Proceso de constitución completado',
            'resumen': {
                'reservas_creadas': resultado['reservas_creadas'],
                'cuentas_pagar_creadas': resultado['cuentas_pagar_creadas'],
                'valor_reservas': str(resultado['valor_reservas']),
                'valor_cuentas_pagar': str(resultado['valor_cuentas_pagar']),
                'valor_total': str(resultado['valor_reservas'] + resultado['valor_cuentas_pagar']),
            },
            'reservas': reservas_data,
            'cuentas_pagar': cuentas_data,
            'errores': resultado['errores'],
            'advertencias_limites': advertencias_limites,
            'limites_art78': limites_post,
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def ejecutar(self, request, pk=None):
        """
        Ejecuta (registra pago de) una reserva presupuestal.
        """
        reserva = self.get_object()
        serializer = EjecutarReservaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        
        try:
            reserva.ejecutar(
                valor=data['valor'],
                usuario=request.user,
                observacion=data.get('observacion')
            )
            
            # Si hay pago relacionado, registrarlo
            if data.get('pago_id'):
                ultimo_movimiento = reserva.movimientos.order_by('-fecha').first()
                if ultimo_movimiento:
                    from apps.presupuestal.infrastructure.models import PagoPresupuestal
                    try:
                        pago = PagoPresupuestal.objects.get(
                            id=data['pago_id'],
                            empresa=request.user.empresa
                        )
                        ultimo_movimiento.pago_relacionado = pago
                        ultimo_movimiento.save()
                    except PagoPresupuestal.DoesNotExist:
                        pass
            
            return Response(
                ReservaPresupuestalDetailSerializer(reserva).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        """
        Cancela parcial o totalmente una reserva.
        El valor cancelado se libera al presupuesto.
        """
        reserva = self.get_object()
        serializer = CancelarReservaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        
        try:
            reserva.cancelar(
                valor=data['valor'],
                usuario=request.user,
                justificacion=data['justificacion']
            )
            
            return Response(
                ReservaPresupuestalDetailSerializer(reserva).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def fenecer(self, request, pk=None):
        """
        Fenece una reserva por vencimiento del plazo.
        Todo el saldo pendiente se libera al presupuesto.
        """
        reserva = self.get_object()
        justificacion = request.data.get('justificacion', '')
        
        try:
            reserva.fenecer(
                usuario=request.user,
                justificacion=justificacion
            )
            
            return Response(
                ReservaPresupuestalDetailSerializer(reserva).data,
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'], url_path='fenecer-vencidas')
    def fenecer_vencidas(self, request):
        """
        Proceso masivo para fenecer todas las reservas vencidas.
        """
        resultado = ReservaPresupuestal.fenecer_reservas_vencidas(
            empresa=request.user.empresa,
            usuario=request.user
        )
        
        return Response({
            'mensaje': 'Proceso de fenecimiento completado',
            'fenecidas': resultado['fenecidas'],
            'valor_liberado': str(resultado['valor_liberado']),
            'errores': resultado['errores']
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def resumen(self, request):
        """
        Obtiene un resumen de reservas para una vigencia de ejecución.
        """
        vigencia_ejecucion = request.query_params.get('vigencia_ejecucion')
        
        if not vigencia_ejecucion:
            return Response(
                {'error': 'Debe proporcionar el parámetro vigencia_ejecucion'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = ReservaPresupuestal.objects.filter(
            empresa=request.user.empresa,
            vigencia_ejecucion__anio=vigencia_ejecucion
        )
        
        # Totales por tipo
        totales_tipo = queryset.values('tipo_reserva').annotate(
            cantidad=Count('id'),
            valor=Sum('valor_constituido')
        )
        
        # Totales por estado
        totales_estado = queryset.values('estado').annotate(
            cantidad=Count('id')
        )
        
        # Totales por tipo de gasto
        totales_gasto = queryset.values('tipo_gasto').annotate(
            valor=Sum('valor_constituido')
        )
        
        # Construir respuesta
        resumen = {
            'total_reservas': 0,
            'total_cuentas_pagar': 0,
            'valor_reservas': Decimal('0.00'),
            'valor_cuentas_pagar': Decimal('0.00'),
            'valor_total': Decimal('0.00'),
            'constituidas': 0,
            'en_ejecucion': 0,
            'ejecutadas': 0,
            'canceladas': 0,
            'fenecidas': 0,
            'funcionamiento': Decimal('0.00'),
            'inversion': Decimal('0.00'),
            'servicio_deuda': Decimal('0.00'),
            'limite_funcionamiento': None,
            'limite_inversion': None,
            'cumple_limite_funcionamiento': True,
            'cumple_limite_inversion': True,
        }
        
        for item in totales_tipo:
            if item['tipo_reserva'] == TipoReserva.RESERVA_PRESUPUESTAL:
                resumen['total_reservas'] = item['cantidad']
                resumen['valor_reservas'] = item['valor'] or Decimal('0.00')
            elif item['tipo_reserva'] == TipoReserva.CUENTA_POR_PAGAR:
                resumen['total_cuentas_pagar'] = item['cantidad']
                resumen['valor_cuentas_pagar'] = item['valor'] or Decimal('0.00')
        
        resumen['valor_total'] = resumen['valor_reservas'] + resumen['valor_cuentas_pagar']
        
        for item in totales_estado:
            estado_key = item['estado'].lower()
            if estado_key in resumen:
                resumen[estado_key] = item['cantidad']
        
        for item in totales_gasto:
            if item['tipo_gasto'] == TipoGastoReserva.FUNCIONAMIENTO:
                resumen['funcionamiento'] = item['valor'] or Decimal('0.00')
            elif item['tipo_gasto'] == TipoGastoReserva.INVERSION:
                resumen['inversion'] = item['valor'] or Decimal('0.00')
            elif item['tipo_gasto'] == TipoGastoReserva.SERVICIO_DEUDA:
                resumen['servicio_deuda'] = item['valor'] or Decimal('0.00')
        
        # Convertir Decimals a strings para JSON
        for key in ['valor_reservas', 'valor_cuentas_pagar', 'valor_total',
                    'funcionamiento', 'inversion', 'servicio_deuda']:
            resumen[key] = str(resumen[key])
        
        return Response(resumen, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'], url_path='validar-limites')
    def validar_limites(self, request):
        """
        Valida que las reservas cumplan con los límites del Art. 78 D.111/96.

        Retorna información detallada de límites para FUNCIONAMIENTO e INVERSION
        incluyendo: apropiación anterior, porcentaje, valor límite, reservas actuales,
        disponible y si excede el límite.
        """
        vigencia_origen = request.query_params.get('vigencia_origen')
        
        if not vigencia_origen:
            return Response(
                {'error': 'Debe proporcionar el parámetro vigencia_origen'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = VigenciaFiscal.objects.get(
                anio=vigencia_origen,
                empresa=request.user.empresa
            )
        except VigenciaFiscal.DoesNotExist:
            return Response(
                {'error': 'Vigencia fiscal no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        resultado = ReservaPresupuestal.validar_limites_reservas(
            empresa=request.user.empresa,
            vigencia_origen=vigencia
        )
        
        return Response(resultado, status=status.HTTP_200_OK)
