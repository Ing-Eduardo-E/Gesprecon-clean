"""
Servicio de Gestión de Cartera

Responsabilidades:
- Calcular intereses de mora según normativa colombiana
- Obtener cartera vencida de suscriptores
- Generar estados de cuenta detallados
- Identificar suscriptores en mora

Normativa aplicable:
- Ley 142/1994 Art. 140: Tasa de mora (~1.5% mensual)
- Código Civil Arts. 1653-1654: Orden de aplicación de pagos
"""

from decimal import Decimal
from typing import Dict, List, Optional
from datetime import date, timedelta

from django.utils import timezone
from django.db.models import Q, Sum, F
from django.core.exceptions import ValidationError

from ...models.factura import Factura, EstadoFactura
from ...models.parametros import ParametrosFacturacion
from ...models.suscriptor import Suscriptor


class CarteraService:
    """
    Servicio para gestión de cartera vencida y cálculo de mora.

    Este servicio centraliza toda la lógica relacionada con:
    - Cálculo de intereses de mora
    - Consulta de deudas pendientes
    - Generación de estados de cuenta
    """

    def __init__(self, empresa):
        """
        Inicializa el servicio para una empresa específica.

        Args:
            empresa: Instancia de Empresa
        """
        self.empresa = empresa
        self._parametros = None

    @property
    def parametros(self) -> ParametrosFacturacion:
        """Obtiene parámetros de facturación (cached)."""
        if self._parametros is None:
            try:
                self._parametros = ParametrosFacturacion.objects.get(empresa=self.empresa)
            except ParametrosFacturacion.DoesNotExist:
                raise ValidationError(
                    f'No existen parámetros de facturación para la empresa {self.empresa.nombre}'
                )
        return self._parametros

    def calcular_intereses_factura(
        self,
        factura: Factura,
        fecha_calculo: Optional[date] = None
    ) -> Decimal:
        """
        Calcula intereses de mora acumulados para una factura.

        Fórmula (Ley 142/1994):
            Intereses = saldo_pendiente × (tasa_mensual/100) × (días_mora/30)

        Args:
            factura: Factura a calcular
            fecha_calculo: Fecha de corte (default: hoy)

        Returns:
            Intereses calculados (Decimal con 2 decimales)

        Examples:
            >>> service = CarteraService(empresa)
            >>> factura.saldo_pendiente = Decimal('100000')
            >>> factura.fecha_vencimiento = date(2025, 1, 1)
            >>> # Calcular al 31 de enero (30 días de mora)
            >>> intereses = service.calcular_intereses_factura(factura, date(2025, 1, 31))
            >>> # Con tasa 1.5% mensual: 100000 * 0.015 * 1 = 1500
            >>> assert intereses == Decimal('1500.00')
        """
        # Solo se calculan intereses sobre facturas liquidadas
        if factura.estado != EstadoFactura.LIQUIDADA:
            return Decimal('0.00')

        # Solo facturas con saldo pendiente generan intereses
        if factura.saldo_pendiente <= 0:
            return Decimal('0.00')

        fecha_calculo = fecha_calculo or timezone.now().date()

        # No hay mora si no ha vencido
        if fecha_calculo <= factura.fecha_vencimiento:
            return Decimal('0.00')

        # Calcular días de mora
        dias_mora = (fecha_calculo - factura.fecha_vencimiento).days

        # Convertir días a meses (base 30 días/mes)
        meses_mora = Decimal(dias_mora) / Decimal('30')

        # Obtener tasa de mora
        tasa_mensual = self.parametros.tasa_interes_mora_mensual

        # Calcular intereses
        intereses = factura.saldo_pendiente * (tasa_mensual / Decimal('100')) * meses_mora

        # Redondear a 2 decimales
        return intereses.quantize(Decimal('0.01'))

    def obtener_cartera_vencida(
        self,
        suscriptor: Suscriptor,
        fecha_corte: Optional[date] = None
    ) -> List[Dict]:
        """
        Obtiene todas las facturas vencidas de un suscriptor con intereses.

        Args:
            suscriptor: Suscriptor a consultar
            fecha_corte: Fecha de corte (default: hoy)

        Returns:
            Lista de diccionarios con estructura:
            [
                {
                    'factura': Factura object,
                    'numero_factura': str,
                    'fecha_emision': date,
                    'fecha_vencimiento': date,
                    'dias_mora': int,
                    'capital': Decimal,
                    'intereses': Decimal,
                    'total': Decimal
                },
                ...
            ]

            Ordenada por fecha_vencimiento ASC (más antigua primero - FIFO)
        """
        fecha_corte = fecha_corte or timezone.now().date()

        # Obtener facturas vencidas con saldo pendiente
        facturas_vencidas = Factura.objects.filter(
            empresa=self.empresa,
            suscriptor=suscriptor,
            estado=EstadoFactura.LIQUIDADA,
            saldo_pendiente__gt=0,
            fecha_vencimiento__lt=fecha_corte
        ).order_by('fecha_vencimiento')  # FIFO: más antiguas primero

        resultado = []

        for factura in facturas_vencidas:
            dias_mora = (fecha_corte - factura.fecha_vencimiento).days
            intereses = self.calcular_intereses_factura(factura, fecha_corte)

            resultado.append({
                'factura': factura,
                'numero_factura': factura.numero_factura,
                'fecha_emision': factura.fecha_emision,
                'fecha_vencimiento': factura.fecha_vencimiento,
                'dias_mora': dias_mora,
                'capital': factura.saldo_pendiente,
                'intereses': intereses,
                'total': factura.saldo_pendiente + intereses
            })

        return resultado

    def calcular_total_deuda(
        self,
        suscriptor: Suscriptor,
        fecha_corte: Optional[date] = None
    ) -> Dict[str, Decimal]:
        """
        Calcula el total de deuda (capital + intereses) de un suscriptor.

        Este método se usa en la preliquidación para agregar saldos anteriores
        a la nueva factura.

        Args:
            suscriptor: Suscriptor a consultar
            fecha_corte: Fecha de corte (default: hoy)

        Returns:
            {
                'capital': Decimal,      # Total de capital pendiente
                'intereses': Decimal,    # Total de intereses acumulados
                'total': Decimal,        # Capital + Intereses
                'facturas': List[Dict]   # Detalle por factura
            }

        Examples:
            >>> service = CarteraService(empresa)
            >>> deuda = service.calcular_total_deuda(suscriptor)
            >>> print(f"Capital: ${deuda['capital']}")
            >>> print(f"Intereses: ${deuda['intereses']}")
            >>> print(f"Total: ${deuda['total']}")
        """
        cartera = self.obtener_cartera_vencida(suscriptor, fecha_corte)

        if not cartera:
            return {
                'capital': Decimal('0.00'),
                'intereses': Decimal('0.00'),
                'total': Decimal('0.00'),
                'facturas': []
            }

        total_capital = sum(item['capital'] for item in cartera)
        total_intereses = sum(item['intereses'] for item in cartera)

        return {
            'capital': total_capital,
            'intereses': total_intereses,
            'total': total_capital + total_intereses,
            'facturas': cartera
        }

    def generar_estado_cuenta(
        self,
        suscriptor: Suscriptor,
        fecha_inicio: Optional[date] = None,
        fecha_fin: Optional[date] = None
    ) -> Dict:
        """
        Genera un estado de cuenta detallado para un suscriptor.

        Incluye:
        - Facturas vencidas con mora
        - Facturas al día (no vencidas)
        - Total adeudado
        - Historial de pagos

        Args:
            suscriptor: Suscriptor a consultar
            fecha_inicio: Fecha inicial del periodo (default: hace 12 meses)
            fecha_fin: Fecha final del periodo (default: hoy)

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
        fecha_fin = fecha_fin or timezone.now().date()
        fecha_inicio = fecha_inicio or (fecha_fin - timedelta(days=365))

        # Cartera vencida
        cartera_vencida = self.obtener_cartera_vencida(suscriptor, fecha_fin)

        # Facturas al día (no vencidas, con saldo)
        facturas_al_dia = Factura.objects.filter(
            empresa=self.empresa,
            suscriptor=suscriptor,
            estado=EstadoFactura.LIQUIDADA,
            saldo_pendiente__gt=0,
            fecha_vencimiento__gte=fecha_fin,
            fecha_emision__gte=fecha_inicio
        ).order_by('fecha_vencimiento')

        facturas_al_dia_detalle = []
        total_al_dia = Decimal('0.00')

        for factura in facturas_al_dia:
            facturas_al_dia_detalle.append({
                'factura': factura,
                'numero_factura': factura.numero_factura,
                'fecha_emision': factura.fecha_emision,
                'fecha_vencimiento': factura.fecha_vencimiento,
                'dias_para_vencer': (factura.fecha_vencimiento - fecha_fin).days,
                'saldo': factura.saldo_pendiente
            })
            total_al_dia += factura.saldo_pendiente

        # Resumen
        total_vencido = sum(item['capital'] for item in cartera_vencida)
        total_intereses = sum(item['intereses'] for item in cartera_vencida)

        return {
            'suscriptor': {
                'id': suscriptor.id,
                'nuid': suscriptor.nuid,
                'deudor': suscriptor.deudor.razon_social,
                'clase_uso': suscriptor.get_clase_uso_display(),
                'estado': suscriptor.get_estado_comercial_display()
            },
            'periodo': {
                'inicio': fecha_inicio,
                'fin': fecha_fin
            },
            'cartera_vencida': cartera_vencida,
            'facturas_al_dia': facturas_al_dia_detalle,
            'resumen': {
                'total_vencido': total_vencido,
                'total_intereses': total_intereses,
                'total_al_dia': total_al_dia,
                'gran_total': total_vencido + total_intereses + total_al_dia,
                'facturas_vencidas': len(cartera_vencida),
                'facturas_al_dia': len(facturas_al_dia_detalle)
            }
        }

    def obtener_suscriptores_en_mora(
        self,
        dias_mora_minimo: int = 1,
        fecha_corte: Optional[date] = None
    ) -> List[Dict]:
        """
        Obtiene todos los suscriptores con facturas en mora.

        Útil para:
        - Reportes de cartera
        - Procesos de cobro
        - Identificación de suspensiones (Ley 142: ≥2 períodos vencidos)

        Args:
            dias_mora_minimo: Días mínimos de mora (default: 1)
            fecha_corte: Fecha de corte (default: hoy)

        Returns:
            Lista de diccionarios:
            [
                {
                    'suscriptor': Suscriptor object,
                    'nuid': str,
                    'deudor': str,
                    'total_capital': Decimal,
                    'total_intereses': Decimal,
                    'total_deuda': Decimal,
                    'facturas_vencidas': int,
                    'dias_mora_maximo': int,
                    'puede_suspender': bool  # ≥2 períodos vencidos
                },
                ...
            ]

            Ordenada por total_deuda DESC (mayor deuda primero)
        """
        fecha_corte = fecha_corte or timezone.now().date()
        fecha_limite = fecha_corte - timedelta(days=dias_mora_minimo)

        # Obtener suscriptores con facturas vencidas
        suscriptores_con_mora = Suscriptor.objects.filter(
            deudor__empresa=self.empresa,
            facturas__estado=EstadoFactura.LIQUIDADA,
            facturas__saldo_pendiente__gt=0,
            facturas__fecha_vencimiento__lt=fecha_limite
        ).distinct()

        resultado = []

        for suscriptor in suscriptores_con_mora:
            deuda = self.calcular_total_deuda(suscriptor, fecha_corte)

            if deuda['total'] > 0:
                facturas_vencidas = deuda['facturas']

                # Días de mora máximo
                dias_mora_max = max(
                    (item['dias_mora'] for item in facturas_vencidas),
                    default=0
                )

                # Ley 142 Art. 140: Puede suspender con ≥2 períodos vencidos
                puede_suspender = len(facturas_vencidas) >= 2

                resultado.append({
                    'suscriptor': suscriptor,
                    'nuid': suscriptor.nuid,
                    'deudor': suscriptor.deudor.razon_social,
                    'total_capital': deuda['capital'],
                    'total_intereses': deuda['intereses'],
                    'total_deuda': deuda['total'],
                    'facturas_vencidas': len(facturas_vencidas),
                    'dias_mora_maximo': dias_mora_max,
                    'puede_suspender': puede_suspender
                })

        # Ordenar por deuda total descendente
        resultado.sort(key=lambda x: x['total_deuda'], reverse=True)

        return resultado

    def verificar_puede_facturar(
        self,
        suscriptor: Suscriptor,
        incluir_mensaje: bool = True
    ) -> tuple[bool, Optional[str]]:
        """
        Verifica si un suscriptor puede ser facturado normalmente.

        Algunas empresas tienen políticas de no facturar consumo nuevo
        si hay mora significativa (ej: >2 períodos).

        Args:
            suscriptor: Suscriptor a verificar
            incluir_mensaje: Si retornar mensaje explicativo

        Returns:
            (puede_facturar: bool, mensaje: str | None)

        Examples:
            >>> puede, mensaje = service.verificar_puede_facturar(suscriptor)
            >>> if not puede:
            >>>     print(f"No se puede facturar: {mensaje}")
        """
        deuda = self.calcular_total_deuda(suscriptor)

        # Sin deuda, puede facturar normalmente
        if deuda['total'] == 0:
            return (True, None) if incluir_mensaje else (True,)

        # Con deuda pero <2 períodos, puede facturar (se agregará saldo anterior)
        if len(deuda['facturas']) < 2:
            return (True, None) if incluir_mensaje else (True,)

        # ≥2 períodos vencidos: política empresarial
        # (Algunas empresas permiten facturar, otras no)
        # Por defecto, PERMITIMOS facturar (se agregará toda la deuda)
        puede = True
        mensaje = None

        if incluir_mensaje and not puede:
            mensaje = (
                f"Suscriptor con {len(deuda['facturas'])} períodos vencidos. "
                f"Deuda total: ${deuda['total']:,.2f}"
            )

        return (puede, mensaje) if incluir_mensaje else (puede,)
