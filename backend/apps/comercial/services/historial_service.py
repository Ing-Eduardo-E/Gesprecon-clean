from decimal import Decimal
from django.db.models import Sum, Count, Avg, Q, F
from django.utils import timezone
from datetime import datetime, timedelta
from ..models import (
    Factura, HistorialConsumo, AuditoriaFacturacion,
    PeriodoFacturacion, EstadoFactura, RecaudoComercial
)


class HistorialService:
    """
    Servicio para consultar y analizar historiales de facturación.

    Proporciona:
    - Historial de facturación por suscriptor
    - Historial de consumo con tendencias
    - Consolidados por periodo
    - Comparativas de consumo
    - Análisis de anomalías
    - Estadísticas de recaudo
    """

    def __init__(self, empresa):
        """
        Args:
            empresa: Instancia de Empresa para filtrar consultas
        """
        self.empresa = empresa

    # ========== HISTORIAL POR SUSCRIPTOR ==========

    def obtener_facturas_suscriptor(self, suscriptor, desde=None, hasta=None):
        """
        Obtiene historial de facturas de un suscriptor.

        Args:
            suscriptor: Instancia de Suscriptor
            desde: Fecha inicio (opcional)
            hasta: Fecha fin (opcional)

        Returns:
            QuerySet: Facturas ordenadas por fecha descendente
        """
        query = Factura.objects.filter(
            empresa=self.empresa,
            suscriptor=suscriptor
        ).exclude(
            estado=EstadoFactura.PRELIQUIDADA  # No incluir preliquidaciones
        )

        if desde:
            query = query.filter(fecha_emision__gte=desde)
        if hasta:
            query = query.filter(fecha_emision__lte=hasta)

        return query.select_related('periodo_facturacion_obj').order_by('-fecha_emision')

    def obtener_consumo_suscriptor(self, suscriptor, num_periodos=12):
        """
        Obtiene historial de consumo de un suscriptor.

        Args:
            suscriptor: Instancia de Suscriptor
            num_periodos: Número de periodos a consultar (default: 12)

        Returns:
            QuerySet: Registros de HistorialConsumo
        """
        return HistorialConsumo.objects.filter(
            suscriptor=suscriptor
        ).select_related('periodo', 'factura').order_by('-created_at')[:num_periodos]

    def obtener_estadisticas_suscriptor(self, suscriptor, num_periodos=6):
        """
        Calcula estadísticas de facturación y consumo de un suscriptor.

        Args:
            suscriptor: Instancia de Suscriptor
            num_periodos: Periodos a analizar (default: 6)

        Returns:
            dict: Estadísticas calculadas
        """
        # Facturas liquidadas recientes
        facturas = self.obtener_facturas_suscriptor(suscriptor).filter(
            estado__in=[EstadoFactura.LIQUIDADA, EstadoFactura.PAGADA]
        )[:num_periodos]

        # Consumos recientes
        consumos = self.obtener_consumo_suscriptor(suscriptor, num_periodos)

        # Calcular estadísticas
        total_facturado = facturas.aggregate(Sum('total_facturado'))['total_facturado__sum'] or Decimal('0')
        total_pagado = facturas.filter(
            estado=EstadoFactura.PAGADA
        ).aggregate(Sum('total_facturado'))['total_facturado__sum'] or Decimal('0')

        promedio_consumo = consumos.aggregate(Avg('consumo'))['consumo__avg'] or Decimal('0')
        anomalias_detectadas = consumos.filter(es_anomalia=True).count()

        return {
            'periodos_analizados': num_periodos,
            'total_facturado': total_facturado,
            'total_pagado': total_pagado,
            'saldo_pendiente': total_facturado - total_pagado,
            'promedio_consumo': round(promedio_consumo, 2),
            'anomalias_detectadas': anomalias_detectadas,
            'ultima_factura': facturas.first(),
            'ultimo_consumo': consumos.first()
        }

    def obtener_tendencia_consumo(self, suscriptor, num_periodos=12):
        """
        Obtiene serie temporal de consumo para gráficos.

        Args:
            suscriptor: Instancia de Suscriptor
            num_periodos: Periodos a analizar

        Returns:
            list: Lista de tuplas (periodo, consumo, es_anomalia)
        """
        consumos = self.obtener_consumo_suscriptor(suscriptor, num_periodos)

        return [
            {
                'periodo': c.periodo.codigo,
                'periodo_nombre': c.periodo.nombre,
                'consumo': float(c.consumo),
                'promedio_6m': float(c.consumo_promedio_ultimos_6_meses),
                'desviacion_pct': float(c.desviacion_porcentual),
                'es_anomalia': c.es_anomalia,
                'motivo_anomalia': c.motivo_anomalia if c.es_anomalia else None
            }
            for c in consumos
        ]

    # ========== HISTORIAL POR PERIODO ==========

    def obtener_consolidado_periodo(self, periodo):
        """
        Obtiene consolidado de facturación del periodo.

        Args:
            periodo: Instancia de PeriodoFacturacion

        Returns:
            dict: Consolidado con estadísticas del periodo
        """
        facturas = Factura.objects.filter(
            empresa=self.empresa,
            periodo_facturacion_obj=periodo
        )

        # Agrupar por estado
        por_estado = facturas.values('estado').annotate(
            cantidad=Count('id'),
            monto=Sum('total_facturado')
        )

        # Calcular totales
        total_suscriptores = facturas.values('suscriptor').distinct().count()
        total_facturado = facturas.aggregate(Sum('total_facturado'))['total_facturado__sum'] or Decimal('0')

        # Recaudo del periodo
        facturas_ids = facturas.values_list('id', flat=True)
        total_recaudado = RecaudoComercial.objects.filter(
            factura_id__in=facturas_ids
        ).aggregate(Sum('valor_pagado'))['valor_pagado__sum'] or Decimal('0')

        # Consumo total
        consumo_total = HistorialConsumo.objects.filter(
            periodo=periodo
        ).aggregate(
            total=Sum('consumo'),
            promedio=Avg('consumo'),
            anomalias=Count('id', filter=Q(es_anomalia=True))
        )

        return {
            'periodo': {
                'codigo': periodo.codigo,
                'nombre': periodo.nombre,
                'estado': periodo.get_estado_display(),
                'fecha_emision': periodo.fecha_facturacion,
                'fecha_vencimiento': periodo.fecha_vencimiento
            },
            'facturacion': {
                'total_suscriptores': total_suscriptores,
                'total_facturado': total_facturado,
                'total_recaudado': total_recaudado,
                'saldo_pendiente': total_facturado - total_recaudado,
                'por_estado': list(por_estado)
            },
            'consumo': {
                'total_m3': consumo_total['total'] or Decimal('0'),
                'promedio_m3': round(consumo_total['promedio'] or Decimal('0'), 2),
                'anomalias_detectadas': consumo_total['anomalias'] or 0
            }
        }

    def obtener_periodos_recientes(self, num_periodos=6):
        """
        Obtiene lista de periodos recientes.

        Args:
            num_periodos: Cantidad de periodos a retornar

        Returns:
            QuerySet: Periodos ordenados descendente
        """
        return PeriodoFacturacion.objects.filter(
            empresa=self.empresa
        ).order_by('-periodo_consumo_inicio')[:num_periodos]

    def comparar_periodos(self, periodo1, periodo2):
        """
        Compara facturación entre dos periodos.

        Args:
            periodo1: Instancia de PeriodoFacturacion
            periodo2: Instancia de PeriodoFacturacion

        Returns:
            dict: Comparativa entre periodos
        """
        cons1 = self.obtener_consolidado_periodo(periodo1)
        cons2 = self.obtener_consolidado_periodo(periodo2)

        def calcular_variacion(val1, val2):
            if val2 == 0:
                return 0
            return ((val1 - val2) / val2) * 100

        return {
            'periodo1': cons1,
            'periodo2': cons2,
            'variaciones': {
                'suscriptores': calcular_variacion(
                    cons1['facturacion']['total_suscriptores'],
                    cons2['facturacion']['total_suscriptores']
                ),
                'facturacion': calcular_variacion(
                    cons1['facturacion']['total_facturado'],
                    cons2['facturacion']['total_facturado']
                ),
                'consumo': calcular_variacion(
                    cons1['consumo']['total_m3'],
                    cons2['consumo']['total_m3']
                ),
                'recaudo': calcular_variacion(
                    cons1['facturacion']['total_recaudado'],
                    cons2['facturacion']['total_recaudado']
                )
            }
        }

    # ========== ANÁLISIS DE ANOMALÍAS ==========

    def obtener_consumos_anomalos(self, periodo=None, umbral_desviacion=50):
        """
        Obtiene consumos detectados como anómalos.

        Args:
            periodo: Periodo específico (opcional, si None trae todos)
            umbral_desviacion: Desviación mínima para considerar anomalía

        Returns:
            QuerySet: Consumos anómalos ordenados por desviación
        """
        query = HistorialConsumo.objects.filter(
            es_anomalia=True,
            suscriptor__deudor__empresa=self.empresa
        ).select_related('suscriptor', 'periodo', 'factura')

        if periodo:
            query = query.filter(periodo=periodo)

        if umbral_desviacion:
            query = query.filter(
                Q(desviacion_porcentual__gte=umbral_desviacion) |
                Q(desviacion_porcentual__lte=-umbral_desviacion)
            )

        return query.order_by('-desviacion_porcentual')

    def analizar_anomalias_periodo(self, periodo):
        """
        Analiza todas las anomalías detectadas en un periodo.

        Args:
            periodo: Instancia de PeriodoFacturacion

        Returns:
            dict: Análisis de anomalías
        """
        anomalias = self.obtener_consumos_anomalos(periodo)

        # Clasificar por motivo
        por_motivo = anomalias.values('motivo_anomalia').annotate(
            cantidad=Count('id')
        )

        # Top 10 mayores desviaciones
        top_anomalias = anomalias[:10]

        return {
            'total_anomalias': anomalias.count(),
            'por_motivo': list(por_motivo),
            'top_10_desviaciones': [
                {
                    'suscriptor': a.suscriptor.nuid,
                    'consumo_actual': float(a.consumo),
                    'promedio_historico': float(a.consumo_promedio_ultimos_6_meses),
                    'desviacion_pct': float(a.desviacion_porcentual),
                    'motivo': a.motivo_anomalia,
                    'factura': a.factura.numero_factura if a.factura else None
                }
                for a in top_anomalias
            ]
        }

    # ========== AUDITORÍA ==========

    def obtener_auditoria_factura(self, factura):
        """
        Obtiene historial completo de auditoría de una factura.

        Args:
            factura: Instancia de Factura

        Returns:
            QuerySet: Registros de auditoría ordenados cronológicamente
        """
        return AuditoriaFacturacion.objects.filter(
            factura=factura
        ).select_related('usuario').order_by('timestamp')

    def obtener_acciones_usuario(self, usuario, desde=None, hasta=None, accion=None):
        """
        Obtiene todas las acciones de facturación de un usuario.

        Args:
            usuario: Instancia de Usuario
            desde: Fecha inicio (opcional)
            hasta: Fecha fin (opcional)
            accion: Tipo de acción a filtrar (opcional)

        Returns:
            QuerySet: Registros de auditoría
        """
        query = AuditoriaFacturacion.objects.filter(
            usuario=usuario,
            factura__empresa=self.empresa
        ).select_related('factura', 'factura__suscriptor')

        if desde:
            query = query.filter(timestamp__gte=desde)
        if hasta:
            query = query.filter(timestamp__lte=hasta)
        if accion:
            query = query.filter(accion=accion)

        return query.order_by('-timestamp')

    # ========== REPORTES ==========

    def generar_reporte_cartera(self):
        """
        Genera reporte de cartera (facturas pendientes de pago).

        Returns:
            dict: Reporte de cartera
        """
        facturas_pendientes = Factura.objects.filter(
            empresa=self.empresa,
            estado=EstadoFactura.LIQUIDADA,
            saldo_pendiente__gt=0
        ).select_related('suscriptor', 'periodo_facturacion_obj')

        # Clasificar por antigüedad
        hoy = timezone.now().date()
        cartera_0_30 = Decimal('0')
        cartera_31_60 = Decimal('0')
        cartera_61_90 = Decimal('0')
        cartera_mas_90 = Decimal('0')

        for factura in facturas_pendientes:
            dias_vencidos = (hoy - factura.fecha_vencimiento).days
            saldo = factura.saldo_pendiente

            if dias_vencidos <= 30:
                cartera_0_30 += saldo
            elif dias_vencidos <= 60:
                cartera_31_60 += saldo
            elif dias_vencidos <= 90:
                cartera_61_90 += saldo
            else:
                cartera_mas_90 += saldo

        total_cartera = cartera_0_30 + cartera_31_60 + cartera_61_90 + cartera_mas_90

        return {
            'total_facturas_pendientes': facturas_pendientes.count(),
            'total_cartera': total_cartera,
            'por_antigüedad': {
                '0_30_dias': cartera_0_30,
                '31_60_dias': cartera_31_60,
                '61_90_dias': cartera_61_90,
                'mas_90_dias': cartera_mas_90
            }
        }
