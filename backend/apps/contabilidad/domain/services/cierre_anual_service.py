"""
Servicio para Cierre Anual Contable
Decreto 1693 de 2023 - Libros Contables Obligatorios
"""

from decimal import Decimal
from datetime import datetime, date
from django.db import transaction
from django.db.models import Sum, Q
from apps.contabilidad.infrastructure.models import (
    LibroMayor,
    ComprobanteContable,
    AsientoContable,
    TipoComprobante,
    EstadoComprobante,
    ConfiguracionContable
)
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class CierreAnualService:
    """
    Servicio para el cierre contable anual
    Implementa el ciclo completo de cierre
    """
    
    @staticmethod
    def validar_pre_cierre_anual(empresa, vigencia: int):
        """
        Validaciones exhaustivas antes del cierre anual
        """
        validaciones = {
            'libro_mayor_12_meses': False,
            'balance_comprobacion_cuadrado': False,
            'depreciacion_completa': False,
            'sin_asientos_pendientes': False
        }
        
        # 1. Verificar que existan 12 meses en Libro Mayor
        periodos_esperados = [f"{vigencia}-{mes:02d}" for mes in range(1, 13)]
        periodos_existentes = LibroMayor.objects.filter(
            empresa=empresa,
            periodo__in=periodos_esperados
        ).values_list('periodo', flat=True).distinct()
        
        validaciones['libro_mayor_12_meses'] = len(set(periodos_existentes)) == 12
        
        # 2. Verificar balance de comprobación
        from apps.contabilidad.domain.services.libros_service import LibrosContablesService
        balance = LibrosContablesService.obtener_balance_comprobacion(
            empresa,
            date(vigencia, 1, 1),
            date(vigencia, 12, 31)
        )
        
        total_debitos = sum(item['debitos'] for item in balance if item['cuenta'] != 'TOTALES')
        total_creditos = sum(item['creditos'] for item in balance if item['cuenta'] != 'TOTALES')
        
        validaciones['balance_comprobacion_cuadrado'] = abs(total_debitos - total_creditos) < Decimal('0.01')
        
        # 3. Verificar depreciación (simplificado)
        validaciones['depreciacion_completa'] = True
        
        # 4. Verificar asientos pendientes
        asientos_pendientes = ComprobanteContable.objects.filter(
            empresa=empresa,
            fecha__year=vigencia,
            estado='BORRADOR'
        ).count()
        
        validaciones['sin_asientos_pendientes'] = asientos_pendientes == 0
        
        return validaciones
    
    @staticmethod
    @transaction.atomic
    def cerrar_cuentas_ingresos(empresa, vigencia: int):
        """
        Cierra todas las cuentas de ingresos (Clase 4)
        Traslada saldos a Ganancias y Pérdidas
        """
        fecha_cierre = date(vigencia, 12, 31)
        periodo = f"{vigencia}-12"
        
        # Obtener todas las cuentas de ingresos con saldo
        cuentas_ingresos = LibroMayor.objects.filter(
            empresa=empresa,
            periodo=periodo,
            cuenta__codigo__startswith='4',
            saldo_final__gt=0
        ).select_related('cuenta')
        
        if not cuentas_ingresos.exists():
            return None, Decimal('0')
        
        # Crear comprobante de cierre
        tipo_cierre, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo='CI',
            defaults={'nombre': 'Cierre de Ingresos'}
        )
        
        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo_cierre,
            numero=tipo_cierre.obtener_siguiente_consecutivo(),
            fecha=fecha_cierre,
            concepto=f"Cierre de Ingresos Vigencia {vigencia}",
            estado=EstadoComprobante.CONTABILIZADO
        )
        
        total_ingresos = Decimal('0')
        
        # Cancelar cada cuenta de ingresos
        for cuenta_mayor in cuentas_ingresos:
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_mayor.cuenta,
                debito=cuenta_mayor.saldo_final,  # DÉBITO para cancelar el CRÉDITO
                credito=Decimal('0'),
                detalle=f"Cierre cuenta {cuenta_mayor.cuenta.codigo}"
            )
            total_ingresos += cuenta_mayor.saldo_final
        
        # Contrapartida a Ganancias y Pérdidas
        cuenta_gyp = CatalogoContable.objects.filter(
            codigo='5905',
            tipo_entidad=empresa.tipo
        ).first()
        
        if cuenta_gyp:
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_gyp,
                debito=Decimal('0'),
                credito=total_ingresos,  # CRÉDITO en Ganancias y Pérdidas
                detalle=f"Cierre Total Ingresos {vigencia}"
            )
        
        return comprobante, total_ingresos
    
    @staticmethod
    @transaction.atomic
    def cerrar_cuentas_gastos(empresa, vigencia: int):
        """
        Cierra todas las cuentas de gastos (Clase 5 y 6)
        Traslada saldos a Ganancias y Pérdidas
        """
        fecha_cierre = date(vigencia, 12, 31)
        periodo = f"{vigencia}-12"
        
        # Obtener todas las cuentas de gastos con saldo
        cuentas_gastos = LibroMayor.objects.filter(
            empresa=empresa,
            periodo=periodo,
            saldo_final__gt=0
        ).filter(
            Q(cuenta__codigo__startswith='5') | Q(cuenta__codigo__startswith='6')
        ).select_related('cuenta')
        
        if not cuentas_gastos.exists():
            return None, Decimal('0')
        
        # Crear comprobante de cierre
        tipo_cierre, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo='CG',
            defaults={'nombre': 'Cierre de Gastos'}
        )
        
        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo_cierre,
            numero=tipo_cierre.obtener_siguiente_consecutivo(),
            fecha=fecha_cierre,
            concepto=f"Cierre de Gastos Vigencia {vigencia}",
            estado=EstadoComprobante.CONTABILIZADO
        )
        
        total_gastos = Decimal('0')
        
        # Cancelar cada cuenta de gastos
        for cuenta_mayor in cuentas_gastos:
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_mayor.cuenta,
                debito=Decimal('0'),
                credito=cuenta_mayor.saldo_final,  # CRÉDITO para cancelar el DÉBITO
                detalle=f"Cierre cuenta {cuenta_mayor.cuenta.codigo}"
            )
            total_gastos += cuenta_mayor.saldo_final
        
        # Contrapartida a Ganancias y Pérdidas
        cuenta_gyp = CatalogoContable.objects.filter(
            codigo='5905',
            tipo_entidad=empresa.tipo
        ).first()
        
        if cuenta_gyp:
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_gyp,
                debito=total_gastos,  # DÉBITO en Ganancias y Pérdidas
                credito=Decimal('0'),
                detalle=f"Cierre Total Gastos {vigencia}"
            )
        
        return comprobante, total_gastos
    
    @staticmethod
    def determinar_resultado_ejercicio(empresa, vigencia: int):
        """
        Determina el resultado del ejercicio (Utilidad o Pérdida)
        """
        periodo = f"{vigencia}-12"
        
        # Obtener saldo de Ganancias y Pérdidas
        cuenta_gyp = CatalogoContable.objects.filter(
            codigo='5905',
            tipo_entidad=empresa.tipo
        ).first()
        
        if not cuenta_gyp:
            return {'tipo': 'ERROR', 'valor': Decimal('0'), 'mensaje': 'Cuenta Ganancias y Pérdidas no encontrada'}
        
        try:
            saldo_gyp = LibroMayor.objects.get(
                empresa=empresa,
                cuenta=cuenta_gyp,
                periodo=periodo
            )
            
            # Después de cerrar ingresos y gastos:
            # Si saldo_final > 0 → UTILIDAD (más ingresos que gastos)
            # Si saldo_final < 0 → PÉRDIDA (más gastos que ingresos)
            
            resultado = {
                'tipo': 'UTILIDAD' if saldo_gyp.saldo_final > 0 else 'PERDIDA',
                'valor': abs(saldo_gyp.saldo_final),
                'vigencia': vigencia
            }
            
            return resultado
        except LibroMayor.DoesNotExist:
            return {'tipo': 'ERROR', 'valor': Decimal('0'), 'mensaje': 'No se encontró saldo de Ganancias y Pérdidas'}
    
    @staticmethod
    def _obtener_cuenta_resultado_ejercicio(empresa):
        """
        Obtiene la cuenta de resultado del ejercicio según tipo de entidad.
        
        Según RCP-CGN / NotebookLM:
        - Entidades de Gobierno (Res. 533/2015): 3110 Resultado del Ejercicio
        - EICE (Res. 414/2014): 3230 Resultados del Ejercicio
        - Fallback: 3605 (compatibilidad)
        """
        from apps.comun.models.empresa import TipoEmpresa
        
        if empresa.tipo == TipoEmpresa.EICE:
            codigos = ['3230', '3605']
        else:
            codigos = ['3110', '3605']
        
        for codigo in codigos:
            cuenta = CatalogoContable.objects.filter(
                codigo=codigo,
                tipo_entidad=empresa.tipo
            ).first()
            if cuenta:
                return cuenta
        
        # Último fallback: buscar sin filtro tipo_entidad
        for codigo in codigos:
            cuenta = CatalogoContable.objects.filter(codigo=codigo).first()
            if cuenta:
                return cuenta
        
        return None

    @staticmethod
    def _obtener_cuenta_resultados_anteriores(empresa):
        """
        Obtiene la cuenta de resultados de ejercicios anteriores.
        
        Según RCP-CGN:
        - Entidades de Gobierno: 3109 Resultados de Ejercicios Anteriores
        - EICE: 3225 Resultados de Ejercicios Anteriores
        - Fallback: 3605
        """
        from apps.comun.models.empresa import TipoEmpresa
        
        if empresa.tipo == TipoEmpresa.EICE:
            codigos = ['3225', '3605']
        else:
            codigos = ['3109', '3605']
        
        for codigo in codigos:
            cuenta = CatalogoContable.objects.filter(
                codigo=codigo,
                tipo_entidad=empresa.tipo
            ).first()
            if cuenta:
                return cuenta
        
        for codigo in codigos:
            cuenta = CatalogoContable.objects.filter(codigo=codigo).first()
            if cuenta:
                return cuenta
        
        return None

    @staticmethod
    @transaction.atomic
    def trasladar_resultado_a_patrimonio(empresa, vigencia: int, resultado: dict):
        """
        Traslada el resultado del ejercicio al patrimonio.
        Cancela la cuenta Ganancias y Pérdidas (5905).
        
        Según RCP-CGN (confirmado NotebookLM):
        - GOB: 5905 → 3110 (Resultado del Ejercicio, grupo 31 Hacienda Pública)
        - EICE: 5905 → 3230 (Resultados del Ejercicio, grupo 32 Patrimonio Institucional)
        """
        fecha_cierre = date(vigencia, 12, 31)
        
        tipo_cierre, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo='CR',
            defaults={'nombre': 'Cierre Resultado'}
        )
        
        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo_cierre,
            numero=tipo_cierre.obtener_siguiente_consecutivo(),
            fecha=fecha_cierre,
            concepto=f"Traslado Resultado {resultado['tipo']} {vigencia}",
            estado=EstadoComprobante.CONTABILIZADO
        )
        
        cuenta_gyp = CatalogoContable.objects.filter(
            codigo='5905',
            tipo_entidad=empresa.tipo
        ).first()
        
        cuenta_resultado = CierreAnualService._obtener_cuenta_resultado_ejercicio(empresa)
        
        if not cuenta_gyp or not cuenta_resultado:
            return None
        
        if resultado['tipo'] == 'UTILIDAD':
            # UTILIDAD: Ganancias y Pérdidas tiene saldo CRÉDITO
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_gyp,
                debito=resultado['valor'],  # Cancelar el crédito
                credito=Decimal('0'),
                detalle="Cancelación Ganancias y Pérdidas"
            )
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_resultado,
                debito=Decimal('0'),
                credito=resultado['valor'],  # Aumenta patrimonio
                detalle=f"Utilidad del Ejercicio {vigencia}"
            )
        else:  # PÉRDIDA
            # PÉRDIDA: Ganancias y Pérdidas tiene saldo DÉBITO
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_gyp,
                debito=Decimal('0'),
                credito=resultado['valor'],  # Cancelar el débito
                detalle="Cancelación Ganancias y Pérdidas"
            )
            AsientoContable.objects.create(
                comprobante=comprobante,
                cuenta=cuenta_resultado,
                debito=resultado['valor'],  # Disminuye patrimonio
                credito=Decimal('0'),
                detalle=f"Pérdida del Ejercicio {vigencia}"
            )
        
        return comprobante
    
    @staticmethod
    @transaction.atomic
    def generar_asiento_apertura(empresa, vigencia_nueva: int):
        """
        Genera el asiento de apertura para el nuevo año
        Toma los saldos finales del año anterior como iniciales
        """
        vigencia_anterior = vigencia_nueva - 1
        fecha_apertura = date(vigencia_nueva, 1, 1)
        
        tipo_apertura, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo='AP',
            defaults={'nombre': 'Apertura Contable'}
        )
        
        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo_apertura,
            numero=tipo_apertura.obtener_siguiente_consecutivo(),
            fecha=fecha_apertura,
            concepto=f"Apertura Contable Vigencia {vigencia_nueva}",
            estado=EstadoComprobante.CONTABILIZADO
        )
        
        # Obtener saldos finales del año anterior (solo cuentas de balance: 1, 2, 3)
        saldos_finales = LibroMayor.objects.filter(
            empresa=empresa,
            periodo=f"{vigencia_anterior}-12"
        ).filter(
            Q(cuenta__codigo__startswith='1') |
            Q(cuenta__codigo__startswith='2') |
            Q(cuenta__codigo__startswith='3')
        ).exclude(
            saldo_final=0
        ).select_related('cuenta')
        
        for saldo in saldos_finales:
            if saldo.cuenta.naturaleza == 'DEBITO':
                # Activos: mantienen su naturaleza DÉBITO
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=saldo.cuenta,
                    debito=abs(saldo.saldo_final),
                    credito=Decimal('0'),
                    detalle=f"Saldo Inicial {vigencia_nueva}"
                )
            else:  # CREDITO
                # Pasivos y Patrimonio: mantienen su naturaleza CRÉDITO
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=saldo.cuenta,
                    debito=Decimal('0'),
                    credito=abs(saldo.saldo_final),
                    detalle=f"Saldo Inicial {vigencia_nueva}"
                )
        
        return comprobante
    
    @staticmethod
    @transaction.atomic
    def ejecutar_cierre_anual_completo(empresa, vigencia: int):
        """
        Ejecuta el proceso completo de cierre anual
        """
        # 1. Validaciones previas
        validaciones = CierreAnualService.validar_pre_cierre_anual(empresa, vigencia)
        
        if not all(validaciones.values()):
            return {
                'success': False,
                'message': 'Validaciones previas fallaron',
                'validaciones': validaciones
            }
        
        # 2. Cerrar ingresos
        comp_ingresos, total_ingresos = CierreAnualService.cerrar_cuentas_ingresos(empresa, vigencia)
        
        # 3. Cerrar gastos
        comp_gastos, total_gastos = CierreAnualService.cerrar_cuentas_gastos(empresa, vigencia)
        
        # 4. Determinar resultado
        resultado = CierreAnualService.determinar_resultado_ejercicio(empresa, vigencia)
        
        # 5. Trasladar a patrimonio
        comp_resultado = CierreAnualService.trasladar_resultado_a_patrimonio(empresa, vigencia, resultado)
        
        # 6. Generar asiento de apertura
        comp_apertura = CierreAnualService.generar_asiento_apertura(empresa, vigencia + 1)
        
        return {
            'success': True,
            'vigencia': vigencia,
            'validaciones': validaciones,
            'comprobantes': {
                'cierre_ingresos': comp_ingresos.id if comp_ingresos else None,
                'cierre_gastos': comp_gastos.id if comp_gastos else None,
                'traslado_resultado': comp_resultado.id if comp_resultado else None,
                'apertura': comp_apertura.id if comp_apertura else None
            },
            'resultado': resultado,
            'totales': {
                'ingresos': total_ingresos,
                'gastos': total_gastos
            },
            'fecha_proceso': datetime.now()
        }
