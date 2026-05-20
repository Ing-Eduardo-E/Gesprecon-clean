from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError

from apps.comun.utils.money import m2
from ..models import Suscriptor, Factura, PeriodoFacturacion, HistorialConsumo
from ..serializers.serializers import (
    HistorialConsumoSerializer,
    AuditoriaFacturacionSerializer,
    FacturaEnhancedSerializer
)
from ..services.historial_service import HistorialService
from ..recaudos.services import CarteraService


class ReportesViewSet(viewsets.ViewSet):
    """
    ViewSet para reportes y consultas de historial.

    No es un ModelViewSet ya que maneja múltiples modelos y
    retorna datos agregados.

    Endpoints disponibles:
    - consumo_suscriptor: Historial de consumo por suscriptor
    - tendencia_consumo: Serie temporal para gráficos
    - estadisticas_suscriptor: Stats completas de un suscriptor
    - consolidado_periodo: Consolidado del periodo
    - comparar_periodos: Comparativa entre 2 periodos
    - anomalias_periodo: Consumos anómalos del periodo
    - auditoria_factura: Historial de auditoría de una factura
    - acciones_usuario: Acciones de facturación por usuario
    - cartera: Reporte de cartera por antigüedad

    Endpoints de Mora (FASE 1):
    - cartera_vencida_suscriptor: Deuda vencida con intereses por suscriptor
    - estado_cuenta_suscriptor: Estado de cuenta completo (vencidas + al día)
    - suscriptores_en_mora: Lista de suscriptores con facturas vencidas
    """
    permission_classes = [IsAuthenticated]

    def _get_user_empresa(self):
        """Devuelve la empresa del usuario autenticado o lanza ValidationError."""
        user_empresa = getattr(self.request.user, 'empresa', None)
        if not user_empresa:
            raise ValidationError('Usuario sin empresa asignada')
        return user_empresa

    def _get_historial_service(self):
        """Helper para obtener instancia de HistorialService."""
        return HistorialService(self._get_user_empresa())

    def _get_tenant_object(self, model, pk, *, empresa, not_found_msg):
        """
        Carga un objeto filtrando por empresa para prevenir IDOR.

        Sustituye el patrón inseguro `Model.objects.get(id=pk)` por uno que
        SIEMPRE incluye `empresa` en el queryset. Si el objeto no existe
        o pertenece a otro tenant, devuelve la misma respuesta 404 para no
        filtrar la existencia (defensa en profundidad).

        Returns:
            Tupla (instancia, None) si se encontró, o (None, Response 404).
        """
        try:
            obj = model.objects.get(pk=pk, empresa=empresa)
        except (model.DoesNotExist, ValueError, TypeError):
            return None, Response(
                {'error': not_found_msg},
                status=status.HTTP_404_NOT_FOUND,
            )
        return obj, None

    @action(detail=False, methods=['get'])
    def consumo_suscriptor(self, request):
        """
        Obtiene historial de consumo de un suscriptor.

        GET /api/comercial/reportes/consumo_suscriptor/?suscriptor_id=123&periodos=12

        Params:
            - suscriptor_id: ID del suscriptor (requerido)
            - periodos: Número de periodos (default: 12)
        """
        suscriptor_id = request.query_params.get('suscriptor_id')
        num_periodos = int(request.query_params.get('periodos', 12))

        if not suscriptor_id:
            return Response({
                'error': 'suscriptor_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        empresa = self._get_user_empresa()
        suscriptor, err = self._get_tenant_object(
            Suscriptor, suscriptor_id,
            empresa=empresa, not_found_msg='Suscriptor no encontrado',
        )
        if err is not None:
            return err

        service = self._get_historial_service()
        consumos = service.obtener_consumo_suscriptor(suscriptor, num_periodos)

        serializer = HistorialConsumoSerializer(consumos, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def tendencia_consumo(self, request):
        """
        Obtiene serie temporal de consumo para gráficos.

        GET /api/comercial/reportes/tendencia_consumo/?suscriptor_id=123&periodos=12

        Returns:
            [
                {
                    'periodo': '2025-01',
                    'periodo_nombre': 'Enero 2025',
                    'consumo': 15.5,
                    'promedio_6m': 14.2,
                    'desviacion_pct': 9.15,
                    'es_anomalia': false
                },
                ...
            ]
        """
        suscriptor_id = request.query_params.get('suscriptor_id')
        num_periodos = int(request.query_params.get('periodos', 12))

        if not suscriptor_id:
            return Response({
                'error': 'suscriptor_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        empresa = self._get_user_empresa()
        suscriptor, err = self._get_tenant_object(
            Suscriptor, suscriptor_id,
            empresa=empresa, not_found_msg='Suscriptor no encontrado',
        )
        if err is not None:
            return err

        service = self._get_historial_service()
        tendencia = service.obtener_tendencia_consumo(suscriptor, num_periodos)

        return Response(tendencia, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def estadisticas_suscriptor(self, request):
        """
        Calcula estadísticas completas de un suscriptor.

        GET /api/comercial/reportes/estadisticas_suscriptor/?suscriptor_id=123&periodos=6

        Returns:
            {
                'periodos_analizados': 6,
                'total_facturado': Decimal,
                'total_pagado': Decimal,
                'saldo_pendiente': Decimal,
                'promedio_consumo': Decimal,
                'anomalias_detectadas': int,
                'ultima_factura': {...},
                'ultimo_consumo': {...}
            }
        """
        suscriptor_id = request.query_params.get('suscriptor_id')
        num_periodos = int(request.query_params.get('periodos', 6))

        if not suscriptor_id:
            return Response({
                'error': 'suscriptor_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        empresa = self._get_user_empresa()
        suscriptor, err = self._get_tenant_object(
            Suscriptor, suscriptor_id,
            empresa=empresa, not_found_msg='Suscriptor no encontrado',
        )
        if err is not None:
            return err

        service = self._get_historial_service()
        stats = service.obtener_estadisticas_suscriptor(suscriptor, num_periodos)

        # Serializar objetos anidados
        if stats.get('ultima_factura'):
            stats['ultima_factura'] = FacturaEnhancedSerializer(stats['ultima_factura']).data
        if stats.get('ultimo_consumo'):
            stats['ultimo_consumo'] = HistorialConsumoSerializer(stats['ultimo_consumo']).data

        return Response(stats, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def consolidado_periodo(self, request):
        """
        Obtiene consolidado de facturación del periodo.

        GET /api/comercial/reportes/consolidado_periodo/?periodo_id=123

        Returns consolidado con facturación, consumo, recaudo.
        """
        periodo_id = request.query_params.get('periodo_id')

        if not periodo_id:
            return Response({
                'error': 'periodo_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        empresa = self._get_user_empresa()
        periodo, err = self._get_tenant_object(
            PeriodoFacturacion, periodo_id,
            empresa=empresa, not_found_msg='Periodo no encontrado',
        )
        if err is not None:
            return err

        service = self._get_historial_service()
        consolidado = service.obtener_consolidado_periodo(periodo)

        return Response(consolidado, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def comparar_periodos(self, request):
        """
        Compara facturación entre dos periodos.

        GET /api/comercial/reportes/comparar_periodos/?periodo1_id=123&periodo2_id=124

        Returns:
            {
                'periodo1': {...},
                'periodo2': {...},
                'variaciones': {
                    'suscriptores': %,
                    'facturacion': %,
                    'consumo': %,
                    'recaudo': %
                }
            }
        """
        periodo1_id = request.query_params.get('periodo1_id')
        periodo2_id = request.query_params.get('periodo2_id')

        if not periodo1_id or not periodo2_id:
            return Response({
                'error': 'periodo1_id y periodo2_id son requeridos'
            }, status=status.HTTP_400_BAD_REQUEST)

        empresa = self._get_user_empresa()
        periodo1, err = self._get_tenant_object(
            PeriodoFacturacion, periodo1_id,
            empresa=empresa, not_found_msg='Uno o ambos periodos no encontrados',
        )
        if err is not None:
            return err
        periodo2, err = self._get_tenant_object(
            PeriodoFacturacion, periodo2_id,
            empresa=empresa, not_found_msg='Uno o ambos periodos no encontrados',
        )
        if err is not None:
            return err

        service = self._get_historial_service()
        comparativa = service.comparar_periodos(periodo1, periodo2)

        return Response(comparativa, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def anomalias_periodo(self, request):
        """
        Obtiene consumos anómalos del periodo.

        GET /api/comercial/reportes/anomalias_periodo/?periodo_id=123

        Returns análisis completo de anomalías.
        """
        periodo_id = request.query_params.get('periodo_id')

        if not periodo_id:
            return Response({
                'error': 'periodo_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        empresa = self._get_user_empresa()
        periodo, err = self._get_tenant_object(
            PeriodoFacturacion, periodo_id,
            empresa=empresa, not_found_msg='Periodo no encontrado',
        )
        if err is not None:
            return err

        service = self._get_historial_service()
        analisis = service.analizar_anomalias_periodo(periodo)

        return Response(analisis, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def auditoria_factura(self, request):
        """
        Obtiene historial de auditoría de una factura.

        GET /api/comercial/reportes/auditoria_factura/?factura_id=123

        Returns lista de acciones ordenadas cronológicamente.
        """
        factura_id = request.query_params.get('factura_id')

        if not factura_id:
            return Response({
                'error': 'factura_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        empresa = self._get_user_empresa()
        factura, err = self._get_tenant_object(
            Factura, factura_id,
            empresa=empresa, not_found_msg='Factura no encontrada',
        )
        if err is not None:
            return err

        service = self._get_historial_service()
        auditoria = service.obtener_auditoria_factura(factura)

        serializer = AuditoriaFacturacionSerializer(auditoria, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def cartera(self, request):
        """
        Genera reporte de cartera por antigüedad.

        GET /api/comercial/reportes/cartera/

        Returns:
            {
                'total_facturas_pendientes': int,
                'total_cartera': Decimal,
                'por_antigüedad': {
                    '0_30_dias': Decimal,
                    '31_60_dias': Decimal,
                    '61_90_dias': Decimal,
                    'mas_90_dias': Decimal
                }
            }
        """
        service = self._get_historial_service()
        reporte = service.generar_reporte_cartera()

        return Response(reporte, status=status.HTTP_200_OK)

    # ==================== FASE 1: Endpoints de Mora ====================

    @action(detail=False, methods=['get'])
    def cartera_vencida_suscriptor(self, request):
        """
        Obtiene cartera vencida con intereses de un suscriptor.

        GET /api/comercial/reportes/cartera_vencida_suscriptor/?suscriptor_id=123

        Returns:
            {
                'suscriptor': {...},
                'total_capital': Decimal,
                'total_intereses': Decimal,
                'total_deuda': Decimal,
                'facturas': [
                    {
                        'numero_factura': str,
                        'fecha_vencimiento': date,
                        'dias_mora': int,
                        'capital': Decimal,
                        'intereses': Decimal,
                        'total': Decimal
                    },
                    ...
                ]
            }
        """
        suscriptor_id = request.query_params.get('suscriptor_id')

        if not suscriptor_id:
            return Response({
                'error': 'suscriptor_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        user_empresa = getattr(request.user, 'empresa', None)
        if not user_empresa:
            return Response({
                'error': 'Usuario sin empresa asignada'
            }, status=status.HTTP_400_BAD_REQUEST)

        suscriptor, err = self._get_tenant_object(
            Suscriptor, suscriptor_id,
            empresa=user_empresa, not_found_msg='Suscriptor no encontrado',
        )
        if err is not None:
            return err

        cartera_service = CarteraService(user_empresa)
        deuda = cartera_service.calcular_total_deuda(suscriptor)

        return Response({
            'suscriptor': {
                'id': suscriptor.id,
                'nuid': suscriptor.nuid,
                'deudor': suscriptor.deudor.razon_social,
                'clase_uso': suscriptor.get_clase_uso_display()
            },
            'total_capital': m2(deuda['capital']),
            'total_intereses': m2(deuda['intereses']),
            'total_deuda': m2(deuda['total']),
            'facturas': [
                {
                    'numero_factura': f['numero_factura'],
                    'fecha_emision': f['fecha_emision'].isoformat(),
                    'fecha_vencimiento': f['fecha_vencimiento'].isoformat(),
                    'dias_mora': f['dias_mora'],
                    'capital': m2(f['capital']),
                    'intereses': m2(f['intereses']),
                    'total': m2(f['total'])
                }
                for f in deuda['facturas']
            ]
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def estado_cuenta_suscriptor(self, request):
        """
        Genera estado de cuenta detallado de un suscriptor.

        GET /api/comercial/reportes/estado_cuenta_suscriptor/?suscriptor_id=123&meses=12

        Incluye facturas vencidas, al día, y resumen completo.

        Returns:
            {
                'suscriptor': {...},
                'periodo': {'inicio': date, 'fin': date},
                'cartera_vencida': [...],
                'facturas_al_dia': [...],
                'resumen': {
                    'total_vencido': Decimal,
                    'total_intereses': Decimal,
                    'total_al_dia': Decimal,
                    'gran_total': Decimal,
                    'facturas_vencidas': int,
                    'facturas_al_dia': int
                }
            }
        """
        suscriptor_id = request.query_params.get('suscriptor_id')
        meses = int(request.query_params.get('meses', 12))

        if not suscriptor_id:
            return Response({
                'error': 'suscriptor_id es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)

        user_empresa = getattr(request.user, 'empresa', None)
        if not user_empresa:
            return Response({
                'error': 'Usuario sin empresa asignada'
            }, status=status.HTTP_400_BAD_REQUEST)

        suscriptor, err = self._get_tenant_object(
            Suscriptor, suscriptor_id,
            empresa=user_empresa, not_found_msg='Suscriptor no encontrado',
        )
        if err is not None:
            return err

        from datetime import timedelta
        from django.utils import timezone

        fecha_fin = timezone.now().date()
        fecha_inicio = fecha_fin - timedelta(days=meses * 30)

        cartera_service = CarteraService(user_empresa)
        estado_cuenta = cartera_service.generar_estado_cuenta(
            suscriptor,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin
        )

        # Serializar fechas y decimales
        return Response({
            'suscriptor': estado_cuenta['suscriptor'],
            'periodo': {
                'inicio': estado_cuenta['periodo']['inicio'].isoformat(),
                'fin': estado_cuenta['periodo']['fin'].isoformat()
            },
            'cartera_vencida': [
                {
                    'numero_factura': f['numero_factura'],
                    'fecha_emision': f['fecha_emision'].isoformat(),
                    'fecha_vencimiento': f['fecha_vencimiento'].isoformat(),
                    'dias_mora': f['dias_mora'],
                    'capital': m2(f['capital']),
                    'intereses': m2(f['intereses']),
                    'total': m2(f['total'])
                }
                for f in estado_cuenta['cartera_vencida']
            ],
            'facturas_al_dia': [
                {
                    'numero_factura': f['numero_factura'],
                    'fecha_emision': f['fecha_emision'].isoformat(),
                    'fecha_vencimiento': f['fecha_vencimiento'].isoformat(),
                    'dias_para_vencer': f['dias_para_vencer'],
                    'saldo': m2(f['saldo'])
                }
                for f in estado_cuenta['facturas_al_dia']
            ],
            'resumen': {
                'total_vencido': m2(estado_cuenta['resumen']['total_vencido']),
                'total_intereses': m2(estado_cuenta['resumen']['total_intereses']),
                'total_al_dia': m2(estado_cuenta['resumen']['total_al_dia']),
                'gran_total': m2(estado_cuenta['resumen']['gran_total']),
                'facturas_vencidas': estado_cuenta['resumen']['facturas_vencidas'],
                'facturas_al_dia': estado_cuenta['resumen']['facturas_al_dia']
            }
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def suscriptores_en_mora(self, request):
        """
        Lista todos los suscriptores con facturas en mora.

        GET /api/comercial/reportes/suscriptores_en_mora/?dias_minimo=1

        Returns:
            [
                {
                    'nuid': str,
                    'deudor': str,
                    'total_capital': Decimal,
                    'total_intereses': Decimal,
                    'total_deuda': Decimal,
                    'facturas_vencidas': int,
                    'dias_mora_maximo': int,
                    'puede_suspender': bool
                },
                ...
            ]
        """
        dias_minimo = int(request.query_params.get('dias_minimo', 1))

        user_empresa = getattr(request.user, 'empresa', None)
        if not user_empresa:
            return Response({
                'error': 'Usuario sin empresa asignada'
            }, status=status.HTTP_400_BAD_REQUEST)

        cartera_service = CarteraService(user_empresa)
        suscriptores_mora = cartera_service.obtener_suscriptores_en_mora(
            dias_mora_minimo=dias_minimo
        )

        # Serializar resultado
        return Response([
            {
                'suscriptor_id': s['suscriptor'].id,
                'nuid': s['nuid'],
                'deudor': s['deudor'],
                'total_capital': m2(s['total_capital']),
                'total_intereses': m2(s['total_intereses']),
                'total_deuda': m2(s['total_deuda']),
                'facturas_vencidas': s['facturas_vencidas'],
                'dias_mora_maximo': s['dias_mora_maximo'],
                'puede_suspender': s['puede_suspender']
            }
            for s in suscriptores_mora
        ], status=status.HTTP_200_OK)
