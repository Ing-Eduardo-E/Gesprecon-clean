"""
Servicio de Balance de Comprobación
RCP - CGN: Estado de saldos por cuenta para verificación contable

El Balance de Comprobación muestra por cada cuenta:
  - Saldo Inicial del período
  - Movimientos Débito del período
  - Movimientos Crédito del período
  - Saldo Final del período

Cumple el principio de verificación de partida doble:
  Suma de Saldos Deudores = Suma de Saldos Acreedores
"""
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import List, Dict, Any, Optional
from django.db.models import Sum, Q

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class BalanceComprobacionService:
    """
    Genera el Balance de Comprobación o de Prueba.
    
    El balance se calcula directamente desde los asientos contables,
    consultando todos los comprobantes CONTABILIZADOS para el período dado.
    """
    
    @classmethod
    def generar_balance(
        cls,
        empresa,
        vigencia: int,
        periodo_mes: Optional[int] = None,   # None = año completo
        incluir_cuentas_cero: bool = False,
        solo_cuentas_movimiento: bool = True,
        tipo_entidad: Optional[str] = None   # 'PUBLICA' o 'EICE'
    ) -> Dict[str, Any]:
        """
        Genera el balance de comprobación para la empresa y período indicados.
        
        Args:
            empresa: Instancia de Empresa
            vigencia: Año fiscal (ej: 2025)
            periodo_mes: Si es None, acumula todo el año. Si es 1-12, filtra ese mes.
            incluir_cuentas_cero: Si True, incluye cuentas sin movimiento
            solo_cuentas_movimiento: Si True, solo cuentas de nivel >= 4 dígitos
            tipo_entidad: Filtrar por 'PUBLICA' o 'EICE' en el catálogo
        
        Returns:
            Dict con:
                - lineas: Lista de líneas del balance
                - totales: Totales de saldos iniciales, débitos, créditos, saldos finales
                - cuadra: bool (partida doble verifica)
                - metadatos: Información del período
        """
        from apps.contabilidad.infrastructure.models import AsientoContable, EstadoComprobante
        
        # Filtros de comprobantes
        filtros_comprobante = {
            'comprobante__empresa': empresa,
            'comprobante__estado': EstadoComprobante.CONTABILIZADO,
            'comprobante__vigencia': vigencia,
        }
        
        # Filtrar por mes si se especifica
        if periodo_mes is not None:
            filtros_comprobante['comprobante__fecha__month'] = periodo_mes
        
        # Agregación por cuenta
        movimientos = (
            AsientoContable.objects
            .filter(**filtros_comprobante)
            .values('cuenta_id', 'cuenta__codigo', 'cuenta__denominacion',
                    'cuenta__clase_contable', 'cuenta__naturaleza',
                    'cuenta__nivel', 'cuenta__tipo_entidad')
            .annotate(
                total_debitos=Sum('debito'),
                total_creditos=Sum('credito'),
            )
            .order_by('cuenta__codigo')
        )
        
        # Filtrar por tipo de entidad si se especifica
        if tipo_entidad:
            movimientos = movimientos.filter(cuenta__tipo_entidad=tipo_entidad)
        
        # Filtrar solo cuentas de movimiento
        if solo_cuentas_movimiento:
            movimientos = movimientos.filter(cuenta__nivel__gte=4)
        
        lineas = []
        total_saldo_inicial_debito = Decimal('0')
        total_saldo_inicial_credito = Decimal('0')
        total_debitos = Decimal('0')
        total_creditos = Decimal('0')
        total_saldo_final_debito = Decimal('0')
        total_saldo_final_credito = Decimal('0')
        
        # Obtener saldos iniciales del libro mayor (período anterior)
        saldos_iniciales = cls._obtener_saldos_iniciales(empresa, vigencia, periodo_mes)
        
        for mov in movimientos:
            cuenta_id = mov['cuenta_id']
            debitos = mov['total_debitos'] or Decimal('0')
            creditos = mov['total_creditos'] or Decimal('0')
            
            saldo_inicial = saldos_iniciales.get(cuenta_id, Decimal('0'))
            naturaleza = mov['cuenta__naturaleza']
            
            # Calcular saldo final según naturaleza
            if naturaleza == 'DEBITO':
                saldo_final = saldo_inicial + debitos - creditos
            else:
                saldo_final = saldo_inicial + creditos - debitos
            
            if not incluir_cuentas_cero and debitos == 0 and creditos == 0 and saldo_inicial == 0:
                continue
            
            linea = {
                'cuenta_id': cuenta_id,
                'codigo': mov['cuenta__codigo'],
                'denominacion': mov['cuenta__denominacion'],
                'clase': str(mov['cuenta__clase_contable']),
                'nivel': mov['cuenta__nivel'],
                'naturaleza': naturaleza,
                'tipo_entidad': mov['cuenta__tipo_entidad'],
                'saldo_inicial': m2(saldo_inicial),
                'debitos': m2(debitos),
                'creditos': m2(creditos),
                'saldo_final': m2(saldo_final),
                # Para el balance: saldo deudor vs acreedor
                'saldo_deudor': m2(max(saldo_final, Decimal('0'))) if naturaleza == 'DEBITO' else 0.0,
                'saldo_acreedor': m2(max(-saldo_final, Decimal('0'))) if naturaleza == 'CREDITO' else 0.0,
            }
            
            # Acumular totales
            total_debitos += debitos
            total_creditos += creditos
            if saldo_inicial > 0:
                if naturaleza == 'DEBITO':
                    total_saldo_inicial_debito += saldo_inicial
                else:
                    total_saldo_inicial_credito += saldo_inicial
            if saldo_final > 0:
                if naturaleza == 'DEBITO':
                    total_saldo_final_debito += saldo_final
                else:
                    total_saldo_final_credito += saldo_final
            
            lineas.append(linea)
        
        # Verificación de partida doble
        diferencia = abs(total_debitos - total_creditos)
        cuadra = diferencia <= Decimal('0.01')
        
        return {
            'lineas': lineas,
            'totales': {
                'saldo_inicial_debito': m2(total_saldo_inicial_debito),
                'saldo_inicial_credito': m2(total_saldo_inicial_credito),
                'total_debitos': m2(total_debitos),
                'total_creditos': m2(total_creditos),
                'saldo_final_debito': m2(total_saldo_final_debito),
                'saldo_final_credito': m2(total_saldo_final_credito),
                'diferencia': m2(diferencia),
            },
            'cuadra': cuadra,
            'metadatos': {
                'empresa': empresa.nombre,
                'nit': empresa.nit,
                'vigencia': vigencia,
                'periodo_mes': periodo_mes,
                'total_cuentas': len(lineas),
            }
        }
    
    @classmethod
    def _obtener_saldos_iniciales(
        cls,
        empresa,
        vigencia: int,
        periodo_mes: Optional[int]
    ) -> Dict[int, Decimal]:
        """
        Obtiene los saldos iniciales de las cuentas para el período.
        
        Si periodo_mes es None (año completo), el saldo inicial viene del
        asiento de apertura de la vigencia.
        Si es un mes específico, viene del cierre del mes anterior.
        """
        from apps.contabilidad.infrastructure.models import LibroMayor, AsientoContable, EstadoComprobante
        
        saldos = {}
        
        if periodo_mes is None or periodo_mes == 1:
            # Saldo inicial = saldos del asiento de apertura de la vigencia
            asientos_apertura = AsientoContable.objects.filter(
                comprobante__empresa=empresa,
                comprobante__vigencia=vigencia,
                comprobante__tipo__codigo='APERTURA',
                comprobante__estado=EstadoComprobante.CONTABILIZADO,
            )
            for asiento in asientos_apertura:
                if asiento.cuenta_id not in saldos:
                    saldos[asiento.cuenta_id] = Decimal('0')
                naturaleza = asiento.cuenta.naturaleza
                if naturaleza == 'DEBITO':
                    saldos[asiento.cuenta_id] += asiento.debito - asiento.credito
                else:
                    saldos[asiento.cuenta_id] += asiento.credito - asiento.debito
        else:
            # Saldo inicial = saldo final del mes anterior en libro mayor
            periodo_anterior = f"{vigencia}-{(periodo_mes - 1):02d}"
            registros_mayor = LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo_anterior
            )
            for reg in registros_mayor:
                saldos[reg.cuenta_id] = reg.saldo_final
        
        return saldos
    
    @classmethod
    def generar_balance_estados_financieros(
        cls,
        empresa,
        vigencia: int,
        tipo_entidad: Optional[str] = None,
        incluir_comparativo: bool = True
    ) -> Dict[str, Any]:
        """
        Genera los datos para los estados financieros completos.
        Agrupa las cuentas por tipo de estado financiero.
        
        Si incluir_comparativo=True, genera también los datos de la vigencia anterior
        para presentación comparativa (obligatorio según NICSP/CGN).
        """
        balance = cls.generar_balance(
            empresa=empresa,
            vigencia=vigencia,
            incluir_cuentas_cero=False,
            solo_cuentas_movimiento=False,
            tipo_entidad=tipo_entidad
        )
        
        # Separar por clase de cuentas
        activos = [l for l in balance['lineas'] if l['clase'] == '1']
        pasivos = [l for l in balance['lineas'] if l['clase'] == '2']
        patrimonio = [l for l in balance['lineas'] if l['clase'] == '3']
        ingresos = [l for l in balance['lineas'] if l['clase'] in ['4', '8']]
        gastos = [l for l in balance['lineas'] if l['clase'] in ['5', '6', '7', '9']]
        
        total_activos = sum(l['saldo_final'] for l in activos)
        total_pasivos = sum(l['saldo_final'] for l in pasivos)
        total_patrimonio = sum(l['saldo_final'] for l in patrimonio)
        total_ingresos = sum(l['saldo_final'] for l in ingresos)
        total_gastos = sum(l['saldo_final'] for l in gastos)
        resultado_ejercicio = total_ingresos - total_gastos
        
        result = {
            'situacion_financiera': {
                'activos': activos,
                'pasivos': pasivos,
                'patrimonio': patrimonio,
                'total_activos': total_activos,
                'total_pasivos_patrimonio': total_pasivos + total_patrimonio,
                'cuadra': abs(total_activos - (total_pasivos + total_patrimonio)) <= 0.01,
            },
            'resultados': {
                'ingresos': ingresos,
                'gastos': gastos,
                'total_ingresos': total_ingresos,
                'total_gastos': total_gastos,
                'resultado_ejercicio': resultado_ejercicio,
                'superavit': resultado_ejercicio >= 0,
            },
            'balance_comprobacion': balance,
        }
        
        # Datos comparativos vigencia anterior
        if incluir_comparativo:
            vigencia_anterior = vigencia - 1
            try:
                balance_ant = cls.generar_balance(
                    empresa=empresa,
                    vigencia=vigencia_anterior,
                    incluir_cuentas_cero=False,
                    solo_cuentas_movimiento=False,
                    tipo_entidad=tipo_entidad
                )
                
                activos_ant = [l for l in balance_ant['lineas'] if l['clase'] == '1']
                pasivos_ant = [l for l in balance_ant['lineas'] if l['clase'] == '2']
                patrimonio_ant = [l for l in balance_ant['lineas'] if l['clase'] == '3']
                ingresos_ant = [l for l in balance_ant['lineas'] if l['clase'] in ['4', '8']]
                gastos_ant = [l for l in balance_ant['lineas'] if l['clase'] in ['5', '6', '7', '9']]
                
                total_activos_ant = sum(l['saldo_final'] for l in activos_ant)
                total_pasivos_ant = sum(l['saldo_final'] for l in pasivos_ant)
                total_patrimonio_ant = sum(l['saldo_final'] for l in patrimonio_ant)
                total_ingresos_ant = sum(l['saldo_final'] for l in ingresos_ant)
                total_gastos_ant = sum(l['saldo_final'] for l in gastos_ant)
                resultado_ant = total_ingresos_ant - total_gastos_ant
                
                result['comparativo'] = {
                    'vigencia': vigencia_anterior,
                    'situacion_financiera': {
                        'activos': activos_ant,
                        'pasivos': pasivos_ant,
                        'patrimonio': patrimonio_ant,
                        'total_activos': total_activos_ant,
                        'total_pasivos_patrimonio': total_pasivos_ant + total_patrimonio_ant,
                    },
                    'resultados': {
                        'ingresos': ingresos_ant,
                        'gastos': gastos_ant,
                        'total_ingresos': total_ingresos_ant,
                        'total_gastos': total_gastos_ant,
                        'resultado_ejercicio': resultado_ant,
                    },
                }
            except Exception:
                # Si no hay datos de vigencia anterior, se omite
                result['comparativo'] = None
        
        return result
