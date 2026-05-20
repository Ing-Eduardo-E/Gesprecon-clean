"""
Servicio para gestión de Libros Contables
Procesamiento automático de Libro Diario y Libro Mayor
"""

from datetime import datetime
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum, Max, Q, Count
from apps.contabilidad.infrastructure.models import (
    LibroDiario,
    LibroMayor,
    ComprobanteContable,
    AsientoContable,
    EstadoComprobante
)


class LibrosContablesService:
    """
    Servicio para gestión automática de libros contables
    Implementa Decreto 1693/2023
    """

    @staticmethod
    @transaction.atomic
    def procesar_comprobante_a_diario(comprobante: ComprobanteContable):
        """
        Registra un comprobante en el Libro Diario
        Solo procesa comprobantes en estado CONTABILIZADO
        """
        if comprobante.estado != EstadoComprobante.CONTABILIZADO:
            return

        # Obtener el último folio para la empresa
        ultimo_folio = LibroDiario.objects.filter(
            empresa=comprobante.empresa
        ).aggregate(max_folio=Max('numero_folio'))['max_folio'] or 0

        # Registrar cada asiento en el libro diario
        for idx, asiento in enumerate(comprobante.asientos.all(), start=1):
            LibroDiario.objects.create(
                empresa=comprobante.empresa,
                comprobante=comprobante,
                numero_folio=ultimo_folio + idx,
                fecha_registro=comprobante.fecha,
                cuenta=asiento.cuenta,
                descripcion=asiento.detalle or comprobante.concepto,
                debito=asiento.debito,
                credito=asiento.credito
            )

    @staticmethod
    @transaction.atomic
    def actualizar_libro_mayor(empresa, periodo: str):
        """
        Actualiza el Libro Mayor para un período específico
        Formato período: 'YYYY-MM'
        
        Args:
            empresa: Instancia de Empresa
            periodo: String en formato 'YYYY-MM'
        """
        # Parsear período
        year, month = map(int, periodo.split('-'))
        
        # Obtener todas las cuentas con movimientos en el período
        cuentas_con_movimiento = LibroDiario.objects.filter(
            empresa=empresa,
            fecha_registro__year=year,
            fecha_registro__month=month
        ).values_list('cuenta', flat=True).distinct()

        for cuenta_id in cuentas_con_movimiento:
            LibrosContablesService._calcular_mayor_cuenta(
                empresa, cuenta_id, periodo
            )

    @staticmethod
    def _calcular_mayor_cuenta(empresa, cuenta_id, periodo):
        """
        Calcula y actualiza el Libro Mayor para una cuenta específica
        """
        from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
        
        cuenta = CatalogoContable.objects.get(id=cuenta_id)
        year, month = map(int, periodo.split('-'))

        # Obtener o crear registro en Libro Mayor
        libro_mayor, created = LibroMayor.objects.get_or_create(
            empresa=empresa,
            cuenta=cuenta,
            periodo=periodo,
            defaults={'saldo_inicial': Decimal('0')}
        )

        # Si no es nuevo, obtener saldo inicial del período anterior
        if not created and libro_mayor.saldo_inicial == 0:
            periodo_anterior = LibrosContablesService._get_periodo_anterior(periodo)
            mayor_anterior = LibroMayor.objects.filter(
                empresa=empresa,
                cuenta=cuenta,
                periodo=periodo_anterior
            ).first()
            
            if mayor_anterior:
                libro_mayor.saldo_inicial = mayor_anterior.saldo_final

        # Calcular totales del período
        movimientos = LibroDiario.objects.filter(
            empresa=empresa,
            cuenta=cuenta,
            fecha_registro__year=year,
            fecha_registro__month=month
        ).aggregate(
            total_debitos=Sum('debito'),
            total_creditos=Sum('credito'),
            num_movimientos=Count('id')
        )

        libro_mayor.total_debitos = movimientos['total_debitos'] or Decimal('0')
        libro_mayor.total_creditos = movimientos['total_creditos'] or Decimal('0')
        libro_mayor.numero_movimientos = movimientos['num_movimientos'] or 0

        # Calcular saldo final según naturaleza de la cuenta
        libro_mayor.calcular_saldo_final()
        libro_mayor.save()

    @staticmethod
    def _get_periodo_anterior(periodo: str) -> str:
        """
        Obtiene el período anterior en formato YYYY-MM
        """
        year, month = map(int, periodo.split('-'))
        if month == 1:
            return f"{year - 1}-12"
        else:
            return f"{year}-{month - 1:02d}"

    @staticmethod
    def obtener_balance_comprobacion(empresa, fecha_inicio, fecha_fin):
        """
        Genera el Balance de Comprobación para un rango de fechas
        
        Returns:
            List[dict]: Lista de cuentas con sus saldos
        """
        from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
        
        # Obtener todas las cuentas con movimientos
        cuentas_con_movimiento = LibroDiario.objects.filter(
            empresa=empresa,
            fecha_registro__gte=fecha_inicio,
            fecha_registro__lte=fecha_fin
        ).values_list('cuenta', flat=True).distinct()

        balance = []
        total_debitos = Decimal('0')
        total_creditos = Decimal('0')

        for cuenta_id in cuentas_con_movimiento:
            cuenta = CatalogoContable.objects.get(id=cuenta_id)
            
            movimientos = LibroDiario.objects.filter(
                empresa=empresa,
                cuenta=cuenta,
                fecha_registro__gte=fecha_inicio,
                fecha_registro__lte=fecha_fin
            ).aggregate(
                debitos=Sum('debito'),
                creditos=Sum('credito')
            )

            debitos = movimientos['debitos'] or Decimal('0')
            creditos = movimientos['creditos'] or Decimal('0')

            # Calcular saldo según naturaleza
            if cuenta.naturaleza == 'DEBITO':
                saldo = debitos - creditos
            else:
                saldo = creditos - debitos

            balance.append({
                'cuenta': cuenta.codigo,
                'nombre': cuenta.nombre_cuenta,
                'debitos': debitos,
                'creditos': creditos,
                'saldo': saldo,
                'naturaleza': cuenta.naturaleza
            })

            total_debitos += debitos
            total_creditos += creditos

        # Agregar totales
        balance.append({
            'cuenta': 'TOTALES',
            'nombre': 'SUMAS IGUALES',
            'debitos': total_debitos,
            'creditos': total_creditos,
            'saldo': total_debitos - total_creditos,
            'naturaleza': None
        })

        return balance

    @staticmethod
    def obtener_libro_diario_periodo(empresa, fecha_inicio, fecha_fin):
        """
        Obtiene registros del Libro Diario para un período
        """
        return LibroDiario.objects.filter(
            empresa=empresa,
            fecha_registro__gte=fecha_inicio,
            fecha_registro__lte=fecha_fin
        ).select_related('comprobante', 'cuenta').order_by('fecha_registro', 'numero_folio')

    @staticmethod
    def obtener_libro_mayor_cuenta(empresa, cuenta, periodo):
        """
        Obtiene el Libro Mayor de una cuenta específica
        """
        return LibroMayor.objects.filter(
            empresa=empresa,
            cuenta=cuenta,
            periodo=periodo
        ).first()
