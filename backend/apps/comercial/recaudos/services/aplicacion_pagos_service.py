"""
Servicio de Aplicación FIFO de Pagos

Responsabilidades:
- Aplicar pagos automáticamente usando FIFO (First In, First Out)
- Distribuir pagos parciales entre múltiples facturas vencidas
- Actualizar estados de facturas según saldo
- Registrar distribución completa en JSON para auditoría

Normativa:
- Código Civil Arts. 1653-1654: Orden legal de aplicación de pagos
  "El pago se imputará a la deuda que el deudor elija, pero
   a falta de declaración, se aplicará a la deuda más gravosa y
   entre varias igualmente gravosas, a la más antigua"

Algoritmo FIFO:
1. Ordenar facturas por fecha_vencimiento ASC (más antiguas primero)
2. Para cada factura:
   a) Aplicar primero a intereses de mora
   b) Luego aplicar al capital (saldo_pendiente)
3. Si queda saldo del pago, continuar con siguiente factura
4. Actualizar estado a PAGADA si saldo_pendiente = 0
"""

from decimal import Decimal

from apps.comun.utils.money import m2
from typing import Dict, List, Optional, Tuple
from datetime import date

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from ...models.suscriptor import Suscriptor
from ...models.factura import Factura, EstadoFactura
from ...models.recaudo import RecaudoComercial, TipoPagoComercial
from .cartera_service import CarteraService


class AplicacionPagosService:
    """
    Servicio para aplicar pagos con distribución FIFO automática.

    Este servicio implementa la lógica completa de distribución inteligente
    de pagos según normativa colombiana (Código Civil 1653-1654).
    """

    def __init__(self, empresa):
        """
        Args:
            empresa: Instancia de Empresa
        """
        self.empresa = empresa
        self.cartera_service = CarteraService(empresa)

    @transaction.atomic
    def registrar_pago(
        self,
        suscriptor: Suscriptor,
        monto: Decimal,
        metodo_pago: str,
        referencia: str = '',
        fecha_pago: Optional[date] = None,
        usuario=None,
        aplicar_fifo: bool = True
    ) -> RecaudoComercial:
        """
        Registra un pago y lo distribuye automáticamente usando FIFO.

        Args:
            suscriptor: Suscriptor que paga
            monto: Monto del pago
            metodo_pago: Método de pago utilizado
            referencia: Referencia del pago
            fecha_pago: Fecha del pago (default: hoy)
            usuario: Usuario que registra el pago
            aplicar_fifo: Si aplicar FIFO automático (default: True)

        Returns:
            RecaudoComercial: Recaudo creado con distribución

        Raises:
            ValidationError: Si hay errores de validación
        """
        fecha_pago = fecha_pago or timezone.now().date()

        # Validar monto
        if monto <= 0:
            raise ValidationError('El monto del pago debe ser mayor a cero')

        # Obtener facturas vencidas con saldo usando FIFO
        facturas_distribucion = self._distribuir_pago_fifo(
            suscriptor,
            monto,
            fecha_pago
        ) if aplicar_fifo else []

        # Determinar factura principal (primera con distribución, si existe)
        factura_principal = facturas_distribucion[0]['factura'] if facturas_distribucion else None

        # Crear recaudo
        recaudo = RecaudoComercial.objects.create(
            suscriptor=suscriptor,
            factura=factura_principal,
            fecha_pago=fecha_pago,
            valor_pagado=monto,
            metodo_pago=metodo_pago,
            referencia=referencia,
            tipo_pago=TipoPagoComercial.NORMAL,
            distribucion_fifo=self._generar_json_distribucion(facturas_distribucion, monto, fecha_pago),
            created_by=usuario
        )

        # Aplicar distribución a cada factura
        if aplicar_fifo:
            self._aplicar_distribucion_a_facturas(facturas_distribucion)

        return recaudo

    def _distribuir_pago_fifo(
        self,
        suscriptor: Suscriptor,
        monto: Decimal,
        fecha_pago: date
    ) -> List[Dict]:
        """
        Distribuye el pago entre facturas usando FIFO.

        Returns:
            List[Dict]: Lista de facturas con distribución aplicada
            [
                {
                    'factura': Factura,
                    'numero_factura': str,
                    'saldo_previo': Decimal,
                    'intereses_previos': Decimal,
                    'monto_a_intereses': Decimal,
                    'monto_a_capital': Decimal,
                    'monto_total_aplicado': Decimal,
                    'saldo_nuevo': Decimal,
                    'intereses_nuevos': Decimal,
                    'estado_nuevo': str
                },
                ...
            ]
        """
        # Obtener facturas vencidas ordenadas por FIFO
        facturas_vencidas = Factura.objects.filter(
            empresa=self.empresa,
            suscriptor=suscriptor,
            estado=EstadoFactura.LIQUIDADA,
            saldo_pendiente__gt=0,
            fecha_vencimiento__lt=fecha_pago
        ).order_by('fecha_vencimiento').select_for_update()  # Lock para evitar race conditions

        monto_restante = monto
        distribucion = []

        for factura in facturas_vencidas:
            if monto_restante <= 0:
                break

            # Calcular intereses al momento del pago
            intereses_mora = factura.calcular_intereses_mora(fecha_pago)
            total_adeudado = factura.saldo_pendiente + intereses_mora

            # Guardar valores previos
            saldo_previo = factura.saldo_pendiente
            intereses_previos = intereses_mora

            # Aplicar primero a intereses, luego a capital
            monto_a_intereses = min(monto_restante, intereses_mora)
            monto_restante -= monto_a_intereses

            monto_a_capital = min(monto_restante, factura.saldo_pendiente)
            monto_restante -= monto_a_capital

            monto_total_aplicado = monto_a_intereses + monto_a_capital

            # Calcular nuevos valores
            nuevo_saldo = factura.saldo_pendiente - monto_a_capital
            nuevos_intereses = intereses_mora - monto_a_intereses

            # Determinar nuevo estado
            estado_nuevo = EstadoFactura.PAGADA if nuevo_saldo <= 0 else EstadoFactura.LIQUIDADA

            distribucion.append({
                'factura': factura,
                'numero_factura': factura.numero_factura,
                'saldo_previo': saldo_previo,
                'intereses_previos': intereses_previos,
                'monto_a_intereses': monto_a_intereses,
                'monto_a_capital': monto_a_capital,
                'monto_total_aplicado': monto_total_aplicado,
                'saldo_nuevo': nuevo_saldo,
                'intereses_nuevos': nuevos_intereses,
                'estado_nuevo': estado_nuevo
            })

        return distribucion

    def _aplicar_distribucion_a_facturas(self, distribucion: List[Dict]):
        """
        Aplica la distribución calculada a las facturas.

        Actualiza saldo_pendiente y estado de cada factura.
        """
        from ...models import AuditoriaFacturacion, AccionAuditoria

        for item in distribucion:
            factura = item['factura']
            estado_anterior = factura.estado

            # Actualizar saldo
            factura.saldo_pendiente = item['saldo_nuevo']

            # Actualizar estado si quedó pagada
            if factura.saldo_pendiente <= 0:
                factura.saldo_pendiente = Decimal('0.00')
                factura.estado = EstadoFactura.PAGADA
                factura.pagada = True

            factura.save()

            # Registrar en auditoría si cambió de estado
            if estado_anterior != factura.estado:
                AuditoriaFacturacion.registrar_accion(
                    factura=factura,
                    accion=AccionAuditoria.PAGO_REGISTRADO,
                    usuario=None,  # Se registra desde RecaudoComercial
                    estado_anterior=estado_anterior,
                    estado_nuevo=factura.estado,
                    valores_nuevos={
                        'monto_aplicado': float(item['monto_total_aplicado']),
                        'monto_a_intereses': float(item['monto_a_intereses']),
                        'monto_a_capital': float(item['monto_a_capital'])
                    }
                )

    def _generar_json_distribucion(
        self,
        distribucion: List[Dict],
        monto_total: Decimal,
        fecha_aplicacion: date
    ) -> dict:
        """
        Genera el JSON de distribución para guardar en RecaudoComercial.

        Returns:
            dict: Estructura JSON con toda la distribución
        """
        return {
            'monto_total': m2(monto_total),
            'fecha_aplicacion': fecha_aplicacion.isoformat(),
            'facturas_afectadas': len(distribucion),
            'facturas': [
                {
                    'factura_id': item['factura'].id,
                    'numero_factura': item['numero_factura'],
                    'saldo_previo': float(item['saldo_previo']),
                    'intereses_previos': float(item['intereses_previos']),
                    'monto_a_intereses': float(item['monto_a_intereses']),
                    'monto_a_capital': float(item['monto_a_capital']),
                    'monto_total_aplicado': float(item['monto_total_aplicado']),
                    'saldo_nuevo': float(item['saldo_nuevo']),
                    'intereses_nuevos': float(item['intereses_nuevos']),
                    'estado_nuevo': item['estado_nuevo']
                }
                for item in distribucion
            ]
        }

    def simular_aplicacion_pago(
        self,
        suscriptor: Suscriptor,
        monto: Decimal,
        fecha_pago: Optional[date] = None
    ) -> dict:
        """
        Simula la aplicación de un pago sin guardarlo en BD.

        Útil para mostrar al usuario cómo se distribuirá su pago
        antes de confirmarlo.

        Args:
            suscriptor: Suscriptor
            monto: Monto a simular
            fecha_pago: Fecha de aplicación (default: hoy)

        Returns:
            {
                'monto_pago': float,
                'facturas_afectadas': int,
                'total_intereses_pagados': float,
                'total_capital_pagado': float,
                'monto_sobrante': float,  # Si paga más de lo que debe
                'distribucion': [...]
            }
        """
        fecha_pago = fecha_pago or timezone.now().date()

        # Simular distribución (sin select_for_update)
        facturas_vencidas = Factura.objects.filter(
            empresa=self.empresa,
            suscriptor=suscriptor,
            estado=EstadoFactura.LIQUIDADA,
            saldo_pendiente__gt=0,
            fecha_vencimiento__lt=fecha_pago
        ).order_by('fecha_vencimiento')

        monto_restante = monto
        distribucion = []
        total_intereses = Decimal('0')
        total_capital = Decimal('0')

        for factura in facturas_vencidas:
            if monto_restante <= 0:
                break

            intereses_mora = factura.calcular_intereses_mora(fecha_pago)
            total_adeudado = factura.saldo_pendiente + intereses_mora

            # Aplicar a intereses primero
            monto_a_intereses = min(monto_restante, intereses_mora)
            monto_restante -= monto_a_intereses
            total_intereses += monto_a_intereses

            # Luego a capital
            monto_a_capital = min(monto_restante, factura.saldo_pendiente)
            monto_restante -= monto_a_capital
            total_capital += monto_a_capital

            distribucion.append({
                'factura_id': factura.id,
                'numero_factura': factura.numero_factura,
                'fecha_vencimiento': factura.fecha_vencimiento.isoformat(),
                'saldo_actual': float(factura.saldo_pendiente),
                'intereses_mora': m2(intereses_mora),
                'total_adeudado': m2(total_adeudado),
                'monto_a_intereses': m2(monto_a_intereses),
                'monto_a_capital': m2(monto_a_capital),
                'monto_total_aplicado': m2(monto_a_intereses + monto_a_capital),
                'saldo_resultante': float(factura.saldo_pendiente - monto_a_capital),
                'quedara_pagada': (factura.saldo_pendiente - monto_a_capital) <= 0
            })

        return {
            'monto_pago': m2(monto),
            'facturas_afectadas': len(distribucion),
            'total_intereses_pagados': m2(total_intereses),
            'total_capital_pagado': m2(total_capital),
            'monto_sobrante': m2(monto_restante),
            'distribucion': distribucion
        }

    def obtener_resumen_deuda(
        self,
        suscriptor: Suscriptor,
        fecha_corte: Optional[date] = None
    ) -> dict:
        """
        Obtiene un resumen completo de la deuda de un suscriptor.

        Útil para mostrar al usuario cuánto debe antes de pagar.

        Returns:
            {
                'total_capital': float,
                'total_intereses': float,
                'total_general': float,
                'facturas_vencidas': int,
                'factura_mas_antigua': {...},
                'facturas': [...]
            }
        """
        fecha_corte = fecha_corte or timezone.now().date()

        deuda = self.cartera_service.calcular_total_deuda(suscriptor, fecha_corte)

        # Encontrar factura más antigua
        factura_mas_antigua = None
        if deuda['facturas']:
            mas_antigua = min(deuda['facturas'], key=lambda f: f['fecha_vencimiento'])
            factura_mas_antigua = {
                'numero_factura': mas_antigua['numero_factura'],
                'fecha_vencimiento': mas_antigua['fecha_vencimiento'].isoformat(),
                'dias_mora': mas_antigua['dias_mora'],
                'capital': float(mas_antigua['capital']),
                'intereses': float(mas_antigua['intereses'])
            }

        return {
            'total_capital': m2(deuda['capital']),
            'total_intereses': m2(deuda['intereses']),
            'total_general': m2(deuda['total']),
            'facturas_vencidas': len(deuda['facturas']),
            'factura_mas_antigua': factura_mas_antigua,
            'facturas': [
                {
                    'numero_factura': f['numero_factura'],
                    'fecha_emision': f['fecha_emision'].isoformat(),
                    'fecha_vencimiento': f['fecha_vencimiento'].isoformat(),
                    'dias_mora': f['dias_mora'],
                    'capital': float(f['capital']),
                    'intereses': float(f['intereses']),
                    'total': float(f['total'])
                }
                for f in deuda['facturas']
            ]
        }
