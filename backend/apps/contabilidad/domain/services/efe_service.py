"""
Servicio de Estado de Flujos de Efectivo (EFE)
RCP - CGN: Obligatorio según NICSP 2 (GOB) / NIC 7 (EICE)

El EFE clasifica los flujos de efectivo en tres categorías:
  1. Actividades de Operación: flujos del giro normal
  2. Actividades de Inversión: adquisición/disposición de activos LP
  3. Actividades de Financiación: cambios en deudas y patrimonio

Soporta método directo (presentación principal CGN) e indirecto.
Incluye presentación comparativa (vigencia actual vs anterior).

Excepción CGN: entidades con tesorería centralizada pueden omitir el EFE
si no administran directamente su efectivo.
"""
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Dict, Any, List, Optional
from django.db.models import Sum, Q

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class EFEService:
    """
    Genera el Estado de Flujos de Efectivo.
    
    Clasificación de cuentas para método directo:
    - Efectivo y equivalentes: 1105 (Caja), 1110 (Bancos), 1115 (Dep. Ahorro)
    - Las contrapartidas determinan la categoría del flujo.
    """
    
    # Cuentas de efectivo y equivalentes de efectivo (clase 11)
    PREFIJOS_EFECTIVO = ['1105', '1110', '1115', '1120']
    
    # Clasificación de contrapartidas por categoría de flujo
    # Operación: ingresos (clase 4), gastos operacionales (clase 5, 51-52),
    #            CxC clientes (1305-1310), CxP proveedores (2305-2335),
    #            retenciones (2365-2370), impuestos (2404-2408)
    CLASIFICACION_OPERACION = {
        'ingresos_operacionales': {
            'nombre': 'Cobros por ingresos operacionales',
            'prefijos': ['4'],
            'tipo': 'entrada'
        },
        'pago_proveedores': {
            'nombre': 'Pagos a proveedores de bienes y servicios',
            'prefijos': ['2305', '2310', '2315', '2335', '51', '52'],
            'tipo': 'salida'
        },
        'pago_nomina': {
            'nombre': 'Pagos a empleados y beneficios',
            'prefijos': ['2505', '2510', '5105', '5110', '5115'],
            'tipo': 'salida'
        },
        'impuestos': {
            'nombre': 'Pagos por impuestos y contribuciones',
            'prefijos': ['2404', '2408', '2365', '2370'],
            'tipo': 'salida'
        },
        'otros_operacion': {
            'nombre': 'Otros flujos de operación',
            'prefijos': ['5', '6'],
            'tipo': 'neto'
        },
    }
    
    CLASIFICACION_INVERSION = {
        'adquisicion_ppe': {
            'nombre': 'Adquisición de propiedad, planta y equipo',
            'prefijos': ['16'],
            'tipo': 'salida'
        },
        'venta_ppe': {
            'nombre': 'Venta de propiedad, planta y equipo',
            'prefijos': ['16'],
            'tipo': 'entrada'
        },
        'inversiones': {
            'nombre': 'Compra/venta de inversiones',
            'prefijos': ['12'],
            'tipo': 'neto'
        },
        'intangibles': {
            'nombre': 'Adquisición de intangibles',
            'prefijos': ['19'],
            'tipo': 'salida'
        },
    }
    
    CLASIFICACION_FINANCIACION = {
        'deuda_lp': {
            'nombre': 'Obtención/pago de préstamos largo plazo',
            'prefijos': ['24', '27'],
            'tipo': 'neto'
        },
        'aportes_capital': {
            'nombre': 'Aportes de capital',
            'prefijos': ['3205', '3105'],
            'tipo': 'entrada'
        },
    }
    
    @classmethod
    def generar_efe(
        cls,
        empresa,
        vigencia: int,
        tipo_entidad: Optional[str] = None,
        metodo: str = 'directo'
    ) -> Dict[str, Any]:
        """
        Genera el Estado de Flujos de Efectivo.
        
        Args:
            empresa: Instancia de Empresa
            vigencia: Año fiscal
            tipo_entidad: 'PUBLICA' o 'EICE'
            metodo: 'directo' (default CGN) o 'indirecto'
        
        Returns:
            Dict con flujos por categoría, efectivo inicial/final y comparativo.
        """
        from apps.contabilidad.infrastructure.models import (
            AsientoContable, EstadoComprobante, LibroMayor
        )
        
        if not tipo_entidad:
            tipo_entidad = 'EICE' if empresa.tipo == 'EICE' else 'PUBLICA'
        
        if metodo == 'directo':
            resultado_actual = cls._calcular_metodo_directo(empresa, vigencia)
        else:
            resultado_actual = cls._calcular_metodo_indirecto(empresa, vigencia, tipo_entidad)
        
        # Efectivo y equivalentes: inicio y fin de período
        efectivo_inicio = cls._obtener_saldo_efectivo(empresa, vigencia, inicio=True)
        efectivo_fin = cls._obtener_saldo_efectivo(empresa, vigencia, inicio=False)
        
        variacion_efectivo = efectivo_fin - efectivo_inicio
        
        # Verificación: variación = operación + inversión + financiación
        flujo_total = (
            resultado_actual['operacion']['subtotal'] +
            resultado_actual['inversion']['subtotal'] +
            resultado_actual['financiacion']['subtotal']
        )
        
        # Comparativo vigencia anterior
        comparativo = None
        try:
            if metodo == 'directo':
                resultado_ant = cls._calcular_metodo_directo(empresa, vigencia - 1)
            else:
                resultado_ant = cls._calcular_metodo_indirecto(empresa, vigencia - 1, tipo_entidad)
            
            efect_inicio_ant = cls._obtener_saldo_efectivo(empresa, vigencia - 1, inicio=True)
            efect_fin_ant = cls._obtener_saldo_efectivo(empresa, vigencia - 1, inicio=False)
            
            if efect_inicio_ant != 0 or efect_fin_ant != 0:
                comparativo = {
                    'vigencia': vigencia - 1,
                    **resultado_ant,
                    'efectivo_inicio': m2(efect_inicio_ant),
                    'efectivo_fin': m2(efect_fin_ant),
                    'variacion_efectivo': m2(efect_fin_ant - efect_inicio_ant),
                }
        except Exception:
            comparativo = None
        
        return {
            'vigencia': vigencia,
            'tipo_entidad': tipo_entidad,
            'metodo': metodo,
            **resultado_actual,
            'efectivo_inicio': m2(efectivo_inicio),
            'efectivo_fin': m2(efectivo_fin),
            'variacion_efectivo': m2(variacion_efectivo),
            'flujo_total_calculado': m2(flujo_total),
            'cuadra': abs(variacion_efectivo - flujo_total) <= Decimal('0.01'),
            'comparativo': comparativo,
            'metadatos': {
                'empresa': empresa.nombre,
                'nit': empresa.nit,
                'marco_normativo': 'NIC 7' if tipo_entidad == 'EICE' else 'NICSP 2',
            }
        }
    
    @classmethod
    def _obtener_saldo_efectivo(cls, empresa, vigencia: int, inicio: bool) -> Decimal:
        """
        Obtiene el saldo de efectivo y equivalentes al inicio o fin de la vigencia.
        """
        from apps.contabilidad.infrastructure.models import LibroMayor, AsientoContable, EstadoComprobante
        
        if inicio:
            # Saldo al inicio = saldo del asiento de apertura (cuentas 11xx)
            asientos = AsientoContable.objects.filter(
                comprobante__empresa=empresa,
                comprobante__vigencia=vigencia,
                comprobante__tipo__codigo='APERTURA',
                comprobante__estado=EstadoComprobante.CONTABILIZADO,
            )
            q_efectivo = Q()
            for prefijo in cls.PREFIJOS_EFECTIVO:
                q_efectivo |= Q(cuenta__codigo__startswith=prefijo)
            asientos = asientos.filter(q_efectivo)
            
            totales = asientos.aggregate(
                total_debitos=Sum('debito'),
                total_creditos=Sum('credito')
            )
            # Efectivo es naturaleza DÉBITO
            return (totales['total_debitos'] or Decimal('0')) - (totales['total_creditos'] or Decimal('0'))
        else:
            # Saldo al fin = libro mayor diciembre
            periodo = f"{vigencia}-12"
            q_efectivo = Q()
            for prefijo in cls.PREFIJOS_EFECTIVO:
                q_efectivo |= Q(cuenta__codigo__startswith=prefijo)
            
            saldos = LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo,
            ).filter(q_efectivo).aggregate(total=Sum('saldo_final'))
            
            if saldos['total']:
                return saldos['total']
            
            # Fallback: calcular desde asientos del año completo
            return cls._calcular_saldo_efectivo_desde_asientos(empresa, vigencia)
    
    @classmethod
    def _calcular_saldo_efectivo_desde_asientos(cls, empresa, vigencia: int) -> Decimal:
        """Calcula saldo de efectivo sumando todos los asientos del año."""
        from apps.contabilidad.infrastructure.models import AsientoContable, EstadoComprobante
        
        q_efectivo = Q()
        for prefijo in cls.PREFIJOS_EFECTIVO:
            q_efectivo |= Q(cuenta__codigo__startswith=prefijo)
        
        totales = AsientoContable.objects.filter(
            comprobante__empresa=empresa,
            comprobante__vigencia=vigencia,
            comprobante__estado=EstadoComprobante.CONTABILIZADO,
        ).filter(q_efectivo).aggregate(
            total_debitos=Sum('debito'),
            total_creditos=Sum('credito')
        )
        
        return (totales['total_debitos'] or Decimal('0')) - (totales['total_creditos'] or Decimal('0'))
    
    @classmethod
    def _calcular_metodo_directo(cls, empresa, vigencia: int) -> Dict[str, Any]:
        """
        Método directo: clasifica los flujos de efectivo según
        la naturaleza de la contrapartida en cada asiento.
        
        Para cada asiento que toque una cuenta de efectivo (11xx),
        la contrapartida determina la categoría del flujo.
        """
        from apps.contabilidad.infrastructure.models import AsientoContable, EstadoComprobante
        
        # Obtener IDs de cuentas de efectivo
        q_efectivo = Q()
        for prefijo in cls.PREFIJOS_EFECTIVO:
            q_efectivo |= Q(codigo__startswith=prefijo)
        cuentas_efectivo_ids = set(
            CatalogoContable.objects.filter(q_efectivo).values_list('id', flat=True)
        )
        
        # Obtener todos los comprobantes contabilizados del año
        asientos = AsientoContable.objects.filter(
            comprobante__empresa=empresa,
            comprobante__vigencia=vigencia,
            comprobante__estado=EstadoComprobante.CONTABILIZADO,
        ).exclude(
            comprobante__tipo__codigo='APERTURA'
        ).select_related('cuenta', 'comprobante')
        
        # Agrupar asientos por comprobante
        comprobantes_asientos: Dict[int, List] = {}
        for asiento in asientos:
            comp_id = asiento.comprobante_id
            if comp_id not in comprobantes_asientos:
                comprobantes_asientos[comp_id] = []
            comprobantes_asientos[comp_id].append(asiento)
        
        # Clasificar flujos
        flujos_operacion = Decimal('0')
        flujos_inversion = Decimal('0')
        flujos_financiacion = Decimal('0')
        
        detalle_operacion = []
        detalle_inversion = []
        detalle_financiacion = []
        
        for comp_id, asientos_comp in comprobantes_asientos.items():
            # Separar líneas de efectivo y contrapartidas
            lineas_efectivo = [a for a in asientos_comp if a.cuenta_id in cuentas_efectivo_ids]
            lineas_contra = [a for a in asientos_comp if a.cuenta_id not in cuentas_efectivo_ids]
            
            if not lineas_efectivo:
                continue
            
            # Calcular flujo neto en efectivo de este comprobante
            flujo_efectivo = sum(a.debito - a.credito for a in lineas_efectivo)
            
            if flujo_efectivo == 0:
                continue
            
            # Clasificar según contrapartida predominante
            categoria = cls._clasificar_por_contrapartida(lineas_contra)
            concepto = asientos_comp[0].comprobante.concepto or ''
            
            item = {
                'comprobante_id': comp_id,
                'concepto': concepto[:100],
                'monto': m2(flujo_efectivo),
            }
            
            if categoria == 'inversion':
                flujos_inversion += flujo_efectivo
                detalle_inversion.append(item)
            elif categoria == 'financiacion':
                flujos_financiacion += flujo_efectivo
                detalle_financiacion.append(item)
            else:
                flujos_operacion += flujo_efectivo
                detalle_operacion.append(item)
        
        return {
            'operacion': {
                'nombre': 'Actividades de Operación',
                'subtotal': m2(flujos_operacion),
                'detalle': cls._agregar_detalle(detalle_operacion),
            },
            'inversion': {
                'nombre': 'Actividades de Inversión',
                'subtotal': m2(flujos_inversion),
                'detalle': cls._agregar_detalle(detalle_inversion),
            },
            'financiacion': {
                'nombre': 'Actividades de Financiación',
                'subtotal': m2(flujos_financiacion),
                'detalle': cls._agregar_detalle(detalle_financiacion),
            },
        }
    
    @classmethod
    def _clasificar_por_contrapartida(cls, lineas_contra: List) -> str:
        """
        Determina la categoría del flujo según las cuentas de contrapartida.
        Retorna 'operacion', 'inversion' o 'financiacion'.
        """
        if not lineas_contra:
            return 'operacion'
        
        # Tomar la cuenta con mayor monto como referencia
        linea_principal = max(
            lineas_contra,
            key=lambda a: abs(a.debito - a.credito)
        )
        codigo = linea_principal.cuenta.codigo
        
        # Inversión: activos no corrientes (clase 12, 16, 17, 18, 19)
        if codigo[:2] in ['12', '16', '17', '18', '19']:
            return 'inversion'
        
        # Financiación: deuda LP (24, 27), patrimonio (3)
        if codigo[:2] in ['24', '27'] or codigo[:1] == '3':
            return 'financiacion'
        
        # Default: operación
        return 'operacion'
    
    @classmethod
    def _agregar_detalle(cls, items: List[Dict]) -> List[Dict]:
        """
        Agrega items similares para producir un resumen manejable.
        Limita a los 20 más significativos por monto absoluto.
        """
        if len(items) <= 20:
            return sorted(items, key=lambda x: abs(x['monto']), reverse=True)
        
        # Tomar top 20 y agregar el resto como "Otros"
        sorted_items = sorted(items, key=lambda x: abs(x['monto']), reverse=True)
        top = sorted_items[:20]
        otros_monto = sum(i['monto'] for i in sorted_items[20:])
        top.append({
            'comprobante_id': None,
            'concepto': f'Otros ({len(sorted_items) - 20} movimientos)',
            'monto': otros_monto,
        })
        return top
    
    @classmethod
    def _calcular_metodo_indirecto(
        cls, empresa, vigencia: int, tipo_entidad: str
    ) -> Dict[str, Any]:
        """
        Método indirecto: parte del resultado del ejercicio y ajusta
        por partidas no monetarias (depreciación, provisiones, etc.)
        y cambios en el capital de trabajo.
        """
        from apps.contabilidad.domain.services.balance_comprobacion_service import (
            BalanceComprobacionService
        )
        from apps.contabilidad.infrastructure.models import AsientoContable, EstadoComprobante
        
        # 1. Obtener resultado del ejercicio
        balance = BalanceComprobacionService.generar_balance(
            empresa=empresa,
            vigencia=vigencia,
            tipo_entidad=tipo_entidad
        )
        
        ingresos = sum(l['saldo_final'] for l in balance['lineas'] if l['clase'] in ['4', '8'])
        gastos = sum(l['saldo_final'] for l in balance['lineas'] if l['clase'] in ['5', '6', '7', '9'])
        resultado_ejercicio = ingresos - gastos
        
        # 2. Ajustes por partidas no monetarias (depreciación, amortización, provisiones)
        ajustes_no_monetarios = cls._calcular_ajustes_no_monetarios(empresa, vigencia)
        
        # 3. Cambios en capital de trabajo
        cambios_kt = cls._calcular_cambios_capital_trabajo(empresa, vigencia)
        
        flujo_operacion = resultado_ejercicio + ajustes_no_monetarios['total'] + cambios_kt['total']
        
        # 4. Inversión y financiación son iguales en ambos métodos
        directo = cls._calcular_metodo_directo(empresa, vigencia)
        
        return {
            'operacion': {
                'nombre': 'Actividades de Operación (Método Indirecto)',
                'subtotal': m2(flujo_operacion),
                'detalle': [
                    {'concepto': 'Resultado del Ejercicio', 'monto': m2(resultado_ejercicio)},
                    *ajustes_no_monetarios['detalle'],
                    *cambios_kt['detalle'],
                ],
            },
            'inversion': directo['inversion'],
            'financiacion': directo['financiacion'],
        }
    
    @classmethod
    def _calcular_ajustes_no_monetarios(cls, empresa, vigencia: int) -> Dict[str, Any]:
        """
        Calcula ajustes por partidas que no representaron flujo de efectivo:
        - Depreciación (5366, 5368)
        - Amortización (5370)
        - Provisiones (5304, 5347, 5351)
        """
        from apps.contabilidad.infrastructure.models import AsientoContable, EstadoComprobante
        
        prefijos_ajuste = {
            'Depreciación': ['5366', '5368'],
            'Amortización': ['5370'],
            'Provisiones y deterioro': ['5304', '5347', '5351'],
        }
        
        detalle = []
        total = Decimal('0')
        
        for nombre, prefijos in prefijos_ajuste.items():
            q_filter = Q()
            for p in prefijos:
                q_filter |= Q(cuenta__codigo__startswith=p)
            
            monto = AsientoContable.objects.filter(
                comprobante__empresa=empresa,
                comprobante__vigencia=vigencia,
                comprobante__estado=EstadoComprobante.CONTABILIZADO,
            ).filter(q_filter).aggregate(
                total_debitos=Sum('debito'),
                total_creditos=Sum('credito')
            )
            
            valor = (monto['total_debitos'] or Decimal('0')) - (monto['total_creditos'] or Decimal('0'))
            if valor != 0:
                # Se suma porque es gasto no monetario (se revierte para flujo)
                detalle.append({
                    'concepto': f'(+) {nombre}',
                    'monto': m2(valor),
                })
                total += valor
        
        return {'total': m2(total), 'detalle': detalle}
    
    @classmethod
    def _calcular_cambios_capital_trabajo(cls, empresa, vigencia: int) -> Dict[str, Any]:
        """
        Calcula cambios en las partidas de capital de trabajo:
        - Δ CxC (1305-1310): aumento = salida, disminución = entrada
        - Δ Inventarios (15xx): aumento = salida
        - Δ CxP (23xx): aumento = entrada, disminución = salida
        - Δ Impuestos (24xx): aumento = entrada
        """
        from apps.contabilidad.infrastructure.models import LibroMayor
        
        partidas_kt = {
            'Δ Cuentas por Cobrar': {'prefijos': ['1305', '1310', '1345'], 'naturaleza': 'DEBITO'},
            'Δ Inventarios': {'prefijos': ['15'], 'naturaleza': 'DEBITO'},
            'Δ Cuentas por Pagar': {'prefijos': ['23'], 'naturaleza': 'CREDITO'},
            'Δ Obligaciones Laborales': {'prefijos': ['25'], 'naturaleza': 'CREDITO'},
            'Δ Impuestos por Pagar': {'prefijos': ['24'], 'naturaleza': 'CREDITO'},
        }
        
        detalle = []
        total = Decimal('0')
        
        for nombre, config in partidas_kt.items():
            q_filter = Q()
            for p in config['prefijos']:
                q_filter |= Q(cuenta__codigo__startswith=p)
            
            # Saldo al inicio (dic vigencia anterior)
            periodo_inicio = f"{vigencia - 1}-12"
            saldo_inicio = LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo_inicio,
            ).filter(q_filter).aggregate(total=Sum('saldo_final'))
            
            # Saldo al final (dic vigencia actual)
            periodo_fin = f"{vigencia}-12"
            saldo_fin = LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo_fin,
            ).filter(q_filter).aggregate(total=Sum('saldo_final'))
            
            inicio = saldo_inicio['total'] or Decimal('0')
            fin = saldo_fin['total'] or Decimal('0')
            cambio = fin - inicio
            
            if cambio != 0:
                # Para activos corrientes: aumento = uso de efectivo (negativo)
                # Para pasivos corrientes: aumento = fuente de efectivo (positivo)
                if config['naturaleza'] == 'DEBITO':
                    efecto = -cambio  # Aumento en activo = menos efectivo
                else:
                    efecto = cambio   # Aumento en pasivo = más efectivo
                
                signo = '(+)' if efecto > 0 else '(-)'
                detalle.append({
                    'concepto': f'{signo} {nombre}',
                    'monto': m2(efecto),
                })
                total += efecto
        
        return {'total': m2(total), 'detalle': detalle}
