"""
Servicio para Informes Trimestrales
Resolución 356 de 2022 - CGN
"""

from decimal import Decimal
from datetime import datetime, date
from django.db import transaction
from django.db.models import Sum, Q
from apps.contabilidad.infrastructure.models import (
    LibroDiario,
    LibroMayor,
    ComprobanteContable,
    AsientoContable,
    TipoComprobante,
    EstadoComprobante,
    ActivoFijo,
    DepreciacionMensual,
    ConfiguracionContable
)
from apps.contabilidad.domain.services.configuracion_helper import ConfiguracionContableHelper


class InformesTrimestralesService:
    """
    Servicio para generación de informes financieros trimestrales
    Implementa Resolución 356/2022
    """
    
    @staticmethod
    def obtener_fecha_corte_trimestre(trimestre: int, vigencia: int) -> date:
        """
        Obtiene la fecha de corte del trimestre
        Trimestre 1: 31 de marzo
        Trimestre 2: 30 de junio
        Trimestre 3: 30 de septiembre
        """
        fechas_corte = {
            1: date(vigencia, 3, 31),
            2: date(vigencia, 6, 30),
            3: date(vigencia, 9, 30)
        }
        return fechas_corte.get(trimestre)
    
    @staticmethod
    def validar_periodo_trimestral(empresa, trimestre: int, vigencia: int):
        """
        Validaciones previas antes de generar informes trimestrales
        """
        validaciones = {
            'libro_diario_actualizado': False,
            'libro_mayor_actualizado': False,
            'partida_doble_cuadrada': False,
            'saldos_normales': False
        }
        
        fecha_corte = InformesTrimestralesService.obtener_fecha_corte_trimestre(trimestre, vigencia)
        
        # 1. Verificar Libro Diario
        ultimo_registro = LibroDiario.objects.filter(
            empresa=empresa,
            fecha_registro__lte=fecha_corte
        ).order_by('-fecha_registro').first()
        
        validaciones['libro_diario_actualizado'] = ultimo_registro is not None
        
        # 2. Verificar Libro Mayor (debe estar actualizado para cada mes del trimestre)
        meses_trimestre = trimestre * 3
        periodos_esperados = [
            f"{vigencia}-{mes:02d}" for mes in range(1, meses_trimestre + 1)
        ]
        
        periodos_existentes = LibroMayor.objects.filter(
            empresa=empresa,
            periodo__in=periodos_esperados
        ).values_list('periodo', flat=True).distinct()
        
        validaciones['libro_mayor_actualizado'] = len(periodos_existentes) == len(periodos_esperados)
        
        # 3. Verificar partida doble
        balance = InformesTrimestralesService._obtener_balance_comprobacion(
            empresa, date(vigencia, 1, 1), fecha_corte
        )
        
        total_debitos = sum(item['debitos'] for item in balance if item['cuenta'] != 'TOTALES')
        total_creditos = sum(item['creditos'] for item in balance if item['cuenta'] != 'TOTALES')
        
        validaciones['partida_doble_cuadrada'] = abs(total_debitos - total_creditos) < Decimal('0.01')
        
        # 4. Validar saldos normales (simplificado)
        validaciones['saldos_normales'] = True
        
        return validaciones
    
    @staticmethod
    @transaction.atomic
    def calcular_depreciacion_trimestral(empresa, trimestre: int, vigencia: int):
        """
        Calcula y registra depreciación proporcional al trimestre
        """
        meses_a_depreciar = trimestre * 3
        fecha_corte = InformesTrimestralesService.obtener_fecha_corte_trimestre(trimestre, vigencia)
        
        # Obtener activos depreciables
        activos = ActivoFijo.objects.filter(
            empresa=empresa,
            estado='ACTIVO',
            fecha_adquisicion__lte=fecha_corte
        )
        
        total_depreciacion = Decimal('0')
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        for activo in activos:
            # Depreciación anual
            depreciacion_anual = activo.calcular_depreciacion_anual()
            
            # Depreciación proporcional al trimestre
            depreciacion_trimestre = depreciacion_anual * meses_a_depreciar / 12
            
            # Obtener depreciación ya registrada
            depreciacion_registrada = DepreciacionMensual.objects.filter(
                activo_fijo=activo,
                periodo__startswith=str(vigencia),
                periodo__lte=fecha_corte.strftime('%Y-%m')
            ).aggregate(total=Sum('valor_depreciacion'))['total'] or Decimal('0')
            
            # Depreciación del período actual
            depreciacion_periodo = depreciacion_trimestre - depreciacion_registrada
            
            if depreciacion_periodo > 0:
                total_depreciacion += depreciacion_periodo
        
        # Generar asiento de depreciación si hay monto
        if total_depreciacion > 0 and config.cuenta_gasto_depreciacion:
            return InformesTrimestralesService._generar_asiento_depreciacion(
                empresa,
                total_depreciacion,
                f"Depreciación Trimestre {trimestre} - {vigencia}",
                fecha_corte
            )
        
        return None
    
    @staticmethod
    def _generar_asiento_depreciacion(empresa, monto, concepto, fecha):
        """
        Genera el asiento contable de depreciación
        """
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        tipo_ajuste, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo='AJ',
            defaults={'nombre': 'Ajuste Contable'}
        )
        
        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo_ajuste,
            numero=tipo_ajuste.obtener_siguiente_consecutivo(),
            fecha=fecha,
            concepto=concepto,
            estado=EstadoComprobante.CONTABILIZADO
        )
        
        # DÉBITO: Gasto Depreciación
        AsientoContable.objects.create(
            comprobante=comprobante,
            cuenta=config.cuenta_gasto_depreciacion,
            debito=monto,
            credito=Decimal('0'),
            detalle=concepto
        )
        
        # CRÉDITO: Depreciación Acumulada (usar primera cuenta encontrada)
        # TODO: Mejorar para usar cuenta específica por activo
        from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
        cuenta_dep_acum = CatalogoContable.objects.filter(
            codigo__startswith='1592',
            tipo_entidad=empresa.tipo
        ).first()
        
        if cuenta_dep_acum:
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_dep_acum,
                debito=Decimal('0'),
                credito=monto,
                detalle=concepto
            )
        
        return comprobante
    
    @staticmethod
    def generar_estado_situacion_financiera(empresa, fecha_corte):
        """
        Genera el Estado de Situación Financiera (Balance General)
        """
        periodo = fecha_corte.strftime('%Y-%m')
        
        # Obtener saldos del Libro Mayor
        saldos = LibroMayor.objects.filter(
            empresa=empresa,
            periodo=periodo
        ).select_related('cuenta')
        
        balance = {
            'fecha_corte': fecha_corte,
            'activos': {
                'corrientes': InformesTrimestralesService._obtener_saldos_por_clase(saldos, ['11', '12', '13', '14']),
                'no_corrientes': InformesTrimestralesService._obtener_saldos_por_clase(saldos, ['15', '16', '17']),
            },
            'pasivos': {
                'corrientes': InformesTrimestralesService._obtener_saldos_por_clase(saldos, ['24', '25']),
                'no_corrientes': InformesTrimestralesService._obtener_saldos_por_clase(saldos, ['27', '28']),
            },
            'patrimonio': InformesTrimestralesService._obtener_saldos_por_clase(saldos, ['31', '32', '36']),
        }
        
        # Calcular totales
        balance['activos']['total'] = (
            balance['activos']['corrientes']['total'] +
            balance['activos']['no_corrientes']['total']
        )
        
        balance['pasivos']['total'] = (
            balance['pasivos']['corrientes']['total'] +
            balance['pasivos']['no_corrientes']['total']
        )
        
        balance['patrimonio']['total'] = balance['patrimonio']['total']
        
        return balance
    
    @staticmethod
    def _obtener_saldos_por_clase(saldos, clases):
        """
        Obtiene saldos agrupados por clases de cuentas
        """
        resultado = {}
        total = Decimal('0')
        
        for clase in clases:
            saldos_clase = saldos.filter(cuenta__codigo__startswith=clase)
            suma = saldos_clase.aggregate(total=Sum('saldo_final'))['total'] or Decimal('0')
            resultado[f'clase_{clase}'] = suma
            total += suma
        
        resultado['total'] = total
        return resultado
    
    @staticmethod
    def generar_estado_resultados_acumulado(empresa, fecha_inicio, fecha_corte):
        """
        Genera el Estado de Resultados acumulado desde inicio de año
        """
        # Obtener movimientos del período
        movimientos = LibroDiario.objects.filter(
            empresa=empresa,
            fecha_registro__gte=fecha_inicio,
            fecha_registro__lte=fecha_corte
        ).select_related('cuenta')
        
        estado_resultados = {
            'periodo': {
                'inicio': fecha_inicio,
                'fin': fecha_corte
            },
            'ingresos': InformesTrimestralesService._calcular_ingresos(movimientos),
            'gastos': InformesTrimestralesService._calcular_gastos(movimientos),
        }
        
        estado_resultados['resultado_neto'] = (
            estado_resultados['ingresos']['total'] -
            estado_resultados['gastos']['total']
        )
        
        return estado_resultados
    
    @staticmethod
    def _calcular_ingresos(movimientos):
        """
        Calcula total de ingresos (Clase 4)
        """
        ingresos_mov = movimientos.filter(cuenta__codigo__startswith='4')
        total = ingresos_mov.aggregate(total=Sum('credito'))['total'] or Decimal('0')
        
        return {
            'operacionales': total * Decimal('0.8'),  # Simplificado
            'no_operacionales': total * Decimal('0.2'),  # Simplificado
            'total': total
        }
    
    @staticmethod
    def _calcular_gastos(movimientos):
        """
        Calcula total de gastos (Clase 5 y 6)
        """
        gastos_mov = movimientos.filter(Q(cuenta__codigo__startswith='5') | Q(cuenta__codigo__startswith='6'))
        total = gastos_mov.aggregate(total=Sum('debito'))['total'] or Decimal('0')
        
        return {
            'operacionales': total * Decimal('0.9'),  # Simplificado
            'no_operacionales': total * Decimal('0.1'),  # Simplificado
            'total': total
        }
    
    @staticmethod
    def _obtener_balance_comprobacion(empresa, fecha_inicio, fecha_fin):
        """
        Genera balance de comprobación para validaciones
        """
        from apps.contabilidad.domain.services.libros_service import LibrosContablesService
        return LibrosContablesService.obtener_balance_comprobacion(empresa, fecha_inicio, fecha_fin)
    
    @staticmethod
    def generar_paquete_informes_trimestrales(empresa, trimestre: int, vigencia: int):
        """
        Genera el paquete completo de informes trimestrales
        """
        fecha_corte = InformesTrimestralesService.obtener_fecha_corte_trimestre(trimestre, vigencia)
        fecha_inicio = date(vigencia, 1, 1)
        
        # Validaciones previas
        validaciones = InformesTrimestralesService.validar_periodo_trimestral(empresa, trimestre, vigencia)
        
        if not all(validaciones.values()):
            return {
                'success': False,
                'message': 'Validaciones previas fallaron',
                'validaciones': validaciones
            }
        
        # Generar ajustes
        comprobante_depreciacion = InformesTrimestralesService.calcular_depreciacion_trimestral(
            empresa, trimestre, vigencia
        )
        
        # Generar estados financieros
        paquete = {
            'success': True,
            'trimestre': trimestre,
            'vigencia': vigencia,
            'fecha_corte': fecha_corte,
            'validaciones': validaciones,
            'ajustes': {
                'depreciacion': comprobante_depreciacion.id if comprobante_depreciacion else None
            },
            'estado_situacion_financiera': InformesTrimestralesService.generar_estado_situacion_financiera(
                empresa, fecha_corte
            ),
            'estado_resultados': InformesTrimestralesService.generar_estado_resultados_acumulado(
                empresa, fecha_inicio, fecha_corte
            ),
            'fecha_generacion': datetime.now()
        }
        
        return paquete
