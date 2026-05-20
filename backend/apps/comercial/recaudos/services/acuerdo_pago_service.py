"""
Servicio de Gestión de Acuerdos de Pago

Responsabilidades:
- Crear acuerdos de pago con validaciones normativas
- Generar cuotas con amortización francesa (si aplica interés)
- Registrar pagos a acuerdos con aplicación FIFO
- Verificar cumplimiento y detectar incumplimientos

Normativa:
- CRA 750/2016: Requisitos de acuerdos de pago
- Ley 142/1994 Art. 140: Condiciones de pago
"""

from decimal import Decimal, ROUND_HALF_UP

from apps.comun.utils.money import m2
from typing import Dict, List, Optional
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from ...models.suscriptor import Suscriptor
from ...models.factura import Factura, EstadoFactura
from ..models import AcuerdoPago, CuotaAcuerdoPago, PagoAcuerdo, EstadoAcuerdo
from .cartera_service import CarteraService


class AcuerdoPagoService:
    """
    Servicio para gestionar acuerdos de pago.

    Implementa toda la lógica de negocio para acuerdos de pago:
    creación, cálculo de cuotas, pagos y verificación de cumplimiento.
    """

    def __init__(self, empresa):
        """
        Args:
            empresa: Instancia de Empresa
        """
        self.empresa = empresa
        self.cartera_service = CarteraService(empresa)

    @transaction.atomic
    def crear_acuerdo(
        self,
        suscriptor: Suscriptor,
        facturas: List[Factura],
        cuota_inicial: Decimal,
        numero_cuotas: int,
        aplica_intereses: bool = False,
        tasa_interes_mensual: Decimal = Decimal('0'),
        fecha_acuerdo: Optional[date] = None,
        usuario=None
    ) -> AcuerdoPago:
        """
        Crea un nuevo acuerdo de pago.

        Args:
            suscriptor: Suscriptor que hace el acuerdo
            facturas: Lista de facturas a incluir en el acuerdo
            cuota_inicial: Monto de la cuota inicial (mínimo 20%)
            numero_cuotas: Número de cuotas para el saldo
            aplica_intereses: Si aplica interés al saldo financiado
            tasa_interes_mensual: Tasa de interés mensual (si aplica)
            fecha_acuerdo: Fecha del acuerdo (default: hoy)
            usuario: Usuario que crea el acuerdo

        Returns:
            AcuerdoPago: Acuerdo creado

        Raises:
            ValidationError: Si no cumple requisitos
        """
        fecha_acuerdo = fecha_acuerdo or timezone.now().date()

        # 1. Validar que no haya acuerdo activo
        self._validar_sin_acuerdo_activo(suscriptor)

        # 2. Validar facturas
        self._validar_facturas(facturas)

        # 3. Calcular totales
        total_capital, total_intereses = self._calcular_totales_facturas(facturas, fecha_acuerdo)
        total_deuda = total_capital + total_intereses

        # 4. Validar cuota inicial (mínimo 20%)
        self._validar_cuota_inicial(cuota_inicial, total_deuda)

        # 5. Validar número de cuotas según estrato
        self._validar_numero_cuotas(numero_cuotas, suscriptor)

        # 6. Calcular saldo a financiar
        saldo_financiado = total_deuda - cuota_inicial

        # 7. Generar código único
        codigo = self._generar_codigo_acuerdo()

        # 8. Crear acuerdo
        acuerdo = AcuerdoPago.objects.create(
            empresa=self.empresa,
            suscriptor=suscriptor,
            codigo=codigo,
            fecha_acuerdo=fecha_acuerdo,
            fecha_primer_vencimiento=fecha_acuerdo + relativedelta(months=1),
            total_deuda=total_deuda,
            total_capital=total_capital,
            total_intereses_congelados=total_intereses,
            cuota_inicial=cuota_inicial,
            saldo_financiado=saldo_financiado,
            saldo_pendiente=saldo_financiado,
            numero_cuotas=numero_cuotas,
            valor_cuota=Decimal('0'),  # Se calculará después
            aplica_intereses=aplica_intereses,
            tasa_interes_mensual=tasa_interes_mensual if aplica_intereses else Decimal('0'),
            estado=EstadoAcuerdo.ACTIVO,
            datos_snapshot=self._generar_snapshot(facturas, fecha_acuerdo),
            created_by=usuario
        )

        # 9. Vincular facturas
        acuerdo.facturas.set(facturas)

        # 10. Generar cuotas
        self._generar_cuotas(acuerdo)

        # 11. Actualizar valor_cuota promedio en el acuerdo
        from django.db.models import Avg
        cuota_promedio = acuerdo.cuotas.aggregate(
            promedio=Avg('valor_total')
        )['promedio'] or Decimal('0')
        acuerdo.valor_cuota = cuota_promedio
        acuerdo.save()

        # 12. Registrar pago de cuota inicial (si se aplicó a facturas)
        # Esto se puede hacer opcionalmente creando un RecaudoComercial

        return acuerdo

    def _validar_sin_acuerdo_activo(self, suscriptor: Suscriptor):
        """Valida que el suscriptor no tenga acuerdo activo"""
        acuerdos_activos = AcuerdoPago.objects.filter(
            suscriptor=suscriptor,
            estado=EstadoAcuerdo.ACTIVO
        ).count()

        if acuerdos_activos > 0:
            raise ValidationError(
                f'El suscriptor {suscriptor.nuid} ya tiene un acuerdo de pago activo. '
                f'Solo se permite un acuerdo activo por suscriptor.'
            )

    def _validar_facturas(self, facturas: List[Factura]):
        """Valida que las facturas sean elegibles para acuerdo"""
        if not facturas:
            raise ValidationError('Debe seleccionar al menos una factura')

        for factura in facturas:
            if factura.estado != EstadoFactura.LIQUIDADA:
                raise ValidationError(
                    f'La factura {factura.numero_factura} no está en estado LIQUIDADA'
                )

            if factura.saldo_pendiente <= 0:
                raise ValidationError(
                    f'La factura {factura.numero_factura} no tiene saldo pendiente'
                )

    def _calcular_totales_facturas(
        self,
        facturas: List[Factura],
        fecha_corte: date
    ) -> tuple[Decimal, Decimal]:
        """
        Calcula totales de capital e intereses de las facturas.

        Returns:
            (total_capital, total_intereses)
        """
        total_capital = Decimal('0')
        total_intereses = Decimal('0')

        for factura in facturas:
            total_capital += factura.saldo_pendiente
            # Calcular intereses al momento del acuerdo (congelados)
            intereses = factura.calcular_intereses_mora(fecha_corte)
            total_intereses += intereses

        return total_capital, total_intereses

    def _validar_cuota_inicial(self, cuota_inicial: Decimal, total_deuda: Decimal):
        """Valida que la cuota inicial sea al menos el 20%"""
        porcentaje_minimo = Decimal('20')
        cuota_minima = (total_deuda * porcentaje_minimo / Decimal('100')).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )

        if cuota_inicial < cuota_minima:
            porcentaje_pagado = (cuota_inicial / total_deuda * Decimal('100')).quantize(
                Decimal('0.1')
            )
            raise ValidationError(
                f'La cuota inicial debe ser al menos el 20% del total adeudado. '
                f'Cuota inicial: ${cuota_inicial:,.2f} ({porcentaje_pagado}%), '
                f'Mínimo requerido: ${cuota_minima:,.2f}'
            )

    def _validar_numero_cuotas(self, numero_cuotas: int, suscriptor: Suscriptor):
        """Valida el plazo máximo según estrato"""
        estrato = getattr(suscriptor.deudor, 'estrato', None)

        if estrato in [1, 2]:
            plazo_maximo = 36  # 36 meses para estratos 1-2
        else:
            plazo_maximo = 24  # 24 meses para otros

        if numero_cuotas > plazo_maximo:
            raise ValidationError(
                f'El número de cuotas excede el máximo permitido. '
                f'Cuotas solicitadas: {numero_cuotas}, '
                f'Máximo permitido (estrato {estrato}): {plazo_maximo} meses'
            )

        if numero_cuotas < 1:
            raise ValidationError('El número de cuotas debe ser al menos 1')

    def _generar_codigo_acuerdo(self) -> str:
        """Genera código único para el acuerdo"""
        from django.db.models import Max

        # Obtener último número
        ultimo = AcuerdoPago.objects.filter(
            empresa=self.empresa
        ).aggregate(Max('id'))['id__max'] or 0

        numero = ultimo + 1
        # Usar vigencia ABIERTA de la empresa en lugar de año calendario
        from apps.comun.models import VigenciaFiscal
        vig = VigenciaFiscal.objects.filter(
            empresa=self.empresa, estado='ABIERTA'
        ).order_by('-anio').first()
        anio = vig.anio if vig else timezone.now().year

        return f"AP-{anio}-{numero:06d}"

    def _generar_snapshot(self, facturas: List[Factura], fecha_corte: date) -> dict:
        """Genera snapshot de datos al momento del acuerdo"""
        return {
            'fecha_corte': fecha_corte.isoformat(),
            'facturas': [
                {
                    'id': f.id,
                    'numero_factura': f.numero_factura,
                    'fecha_emision': f.fecha_emision.isoformat(),
                    'fecha_vencimiento': f.fecha_vencimiento.isoformat(),
                    'saldo_pendiente': float(f.saldo_pendiente),
                    'intereses_calculados': float(f.calcular_intereses_mora(fecha_corte))
                }
                for f in facturas
            ]
        }

    def _generar_cuotas(self, acuerdo: AcuerdoPago):
        """
        Genera cuotas del acuerdo.

        Si aplica_intereses=True: Amortización francesa
        Si aplica_intereses=False: Cuotas iguales de capital
        """
        if acuerdo.aplica_intereses and acuerdo.tasa_interes_mensual > 0:
            self._generar_cuotas_con_interes(acuerdo)
        else:
            self._generar_cuotas_sin_interes(acuerdo)

    def _generar_cuotas_sin_interes(self, acuerdo: AcuerdoPago):
        """
        Genera cuotas sin interés (solo capital dividido).

        Cada cuota tiene el mismo capital, excepto la última que ajusta residuos.
        """
        cuota_capital = (acuerdo.saldo_financiado / acuerdo.numero_cuotas).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )

        saldo_acumulado = acuerdo.saldo_financiado
        fecha_vencimiento = acuerdo.fecha_primer_vencimiento

        for i in range(1, acuerdo.numero_cuotas + 1):
            # Ajustar última cuota para residuos
            if i == acuerdo.numero_cuotas:
                cuota_capital = saldo_acumulado

            CuotaAcuerdoPago.objects.create(
                acuerdo=acuerdo,
                numero_cuota=i,
                fecha_vencimiento=fecha_vencimiento,
                valor_capital=cuota_capital,
                valor_interes=Decimal('0'),
                valor_total=cuota_capital,
                saldo_pendiente=cuota_capital
            )

            saldo_acumulado -= cuota_capital
            fecha_vencimiento += relativedelta(months=1)

    def _generar_cuotas_con_interes(self, acuerdo: AcuerdoPago):
        """
        Genera cuotas con interés usando amortización francesa.

        Fórmula de cuota fija:
            C = P × [r(1+r)^n] / [(1+r)^n - 1]

        Donde:
            C = Cuota fija
            P = Principal (saldo financiado)
            r = Tasa de interés mensual (decimal)
            n = Número de cuotas
        """
        P = acuerdo.saldo_financiado
        r = acuerdo.tasa_interes_mensual / Decimal('100')  # Convertir a decimal
        n = acuerdo.numero_cuotas

        # Calcular cuota fija
        if r > 0:
            # Fórmula francesa
            factor = (Decimal('1') + r) ** n
            cuota_fija = (P * r * factor / (factor - Decimal('1'))).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP
            )
        else:
            # Sin interés, dividir capital
            cuota_fija = (P / n).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        saldo_restante = P
        fecha_vencimiento = acuerdo.fecha_primer_vencimiento

        for i in range(1, n + 1):
            # Calcular interés sobre saldo restante
            interes = (saldo_restante * r).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

            # Capital = Cuota - Interés
            capital = cuota_fija - interes

            # Ajustar última cuota para residuos
            if i == n:
                capital = saldo_restante
                cuota_total = capital + interes
            else:
                cuota_total = cuota_fija

            CuotaAcuerdoPago.objects.create(
                acuerdo=acuerdo,
                numero_cuota=i,
                fecha_vencimiento=fecha_vencimiento,
                valor_capital=capital,
                valor_interes=interes,
                valor_total=cuota_total,
                saldo_pendiente=cuota_total
            )

            saldo_restante -= capital
            fecha_vencimiento += relativedelta(months=1)

    @transaction.atomic
    def registrar_pago_acuerdo(
        self,
        acuerdo: AcuerdoPago,
        monto: Decimal,
        metodo_pago: str,
        referencia: str = '',
        fecha_pago: Optional[date] = None,
        usuario=None
    ) -> PagoAcuerdo:
        """
        Registra un pago al acuerdo y lo distribuye entre cuotas vencidas (FIFO).

        Args:
            acuerdo: Acuerdo de pago
            monto: Monto del pago
            metodo_pago: Método de pago
            referencia: Referencia del pago
            fecha_pago: Fecha del pago (default: hoy)
            usuario: Usuario que registra

        Returns:
            PagoAcuerdo: Pago registrado

        Raises:
            ValidationError: Si el acuerdo no permite pagos
        """
        fecha_pago = fecha_pago or timezone.now().date()

        # Validar estado del acuerdo
        if acuerdo.estado != EstadoAcuerdo.ACTIVO:
            raise ValidationError('Solo se pueden registrar pagos en acuerdos ACTIVOS')

        if monto <= 0:
            raise ValidationError('El monto del pago debe ser mayor a cero')

        # Aplicar pago a cuotas (FIFO: vencidas primero, luego por número)
        distribucion = self._aplicar_pago_a_cuotas(acuerdo, monto, fecha_pago)

        # Crear registro de pago
        pago = PagoAcuerdo.objects.create(
            acuerdo=acuerdo,
            fecha_pago=fecha_pago,
            valor_pago=monto,
            metodo_pago=metodo_pago,
            referencia=referencia,
            distribucion=distribucion,
            created_by=usuario
        )

        # Actualizar saldo pendiente del acuerdo
        acuerdo.saldo_pendiente -= monto
        if acuerdo.saldo_pendiente < 0:
            acuerdo.saldo_pendiente = Decimal('0')
        acuerdo.save()

        # Verificar si el acuerdo se cumplió
        if acuerdo.saldo_pendiente == 0:
            acuerdo.marcar_cumplido()

        return pago

    def _aplicar_pago_a_cuotas(
        self,
        acuerdo: AcuerdoPago,
        monto: Decimal,
        fecha_pago: date
    ) -> dict:
        """
        Aplica pago a cuotas usando FIFO.

        Prioridad:
        1. Cuotas vencidas (más antiguas primero)
        2. Cuotas por vencer (por número de cuota)

        Returns:
            dict: Distribución del pago entre cuotas
        """
        from django.db import models

        # Obtener cuotas pendientes ordenadas por FIFO
        cuotas_pendientes = acuerdo.cuotas.filter(
            saldo_pendiente__gt=0
        ).order_by('fecha_vencimiento', 'numero_cuota')

        monto_restante = monto
        distribucion = {
            'cuotas': [],
            'total_aplicado': m2(monto),
            'fecha_aplicacion': fecha_pago.isoformat()
        }

        for cuota in cuotas_pendientes:
            if monto_restante <= 0:
                break

            # Calcular cuánto aplicar a esta cuota
            monto_aplicar = min(monto_restante, cuota.saldo_pendiente)

            # Actualizar cuota
            cuota.saldo_pendiente -= monto_aplicar
            if cuota.saldo_pendiente <= 0:
                cuota.saldo_pendiente = Decimal('0')
                cuota.pagada = True
                cuota.fecha_pago = fecha_pago
            cuota.save()

            # Registrar en distribución
            distribucion['cuotas'].append({
                'numero_cuota': cuota.numero_cuota,
                'monto_aplicado': m2(monto_aplicar),
                'saldo_previo': m2(cuota.saldo_pendiente + monto_aplicar),
                'saldo_nuevo': m2(cuota.saldo_pendiente),
                'pagada': cuota.pagada
            })

            monto_restante -= monto_aplicar

        return distribucion

    def verificar_estado_acuerdo(self, acuerdo: AcuerdoPago):
        """
        Verifica el estado del acuerdo y detecta incumplimientos.

        Marca como INCUMPLIDO si tiene cuotas vencidas no pagadas.
        """
        if acuerdo.estado != EstadoAcuerdo.ACTIVO:
            return  # Solo verificar acuerdos activos

        # Verificar cuotas vencidas
        cuotas_vencidas_impagas = acuerdo.cuotas.filter(
            pagada=False,
            fecha_vencimiento__lt=timezone.now().date()
        ).count()

        if cuotas_vencidas_impagas > 0:
            acuerdo.marcar_incumplido()

    def simular_acuerdo(
        self,
        suscriptor: Suscriptor,
        facturas: List[Factura],
        cuota_inicial: Decimal,
        numero_cuotas: int,
        aplica_intereses: bool = False,
        tasa_interes_mensual: Decimal = Decimal('0')
    ) -> dict:
        """
        Simula un acuerdo de pago sin crearlo en la BD.

        Returns:
            {
                'total_deuda': Decimal,
                'cuota_inicial': Decimal,
                'saldo_financiado': Decimal,
                'numero_cuotas': int,
                'valor_cuota_promedio': Decimal,
                'plan_pagos': [...]
            }
        """
        # Calcular totales
        total_capital, total_intereses = self._calcular_totales_facturas(
            facturas,
            timezone.now().date()
        )
        total_deuda = total_capital + total_intereses

        # Validar cuota inicial
        if cuota_inicial < total_deuda * Decimal('0.2'):
            porcentaje = (cuota_inicial / total_deuda * 100).quantize(Decimal('0.1'))
            raise ValidationError(
                f'Cuota inicial insuficiente. Mínimo 20% (${total_deuda * Decimal("0.2"):,.2f}), '
                f'proporcionado: {porcentaje}%'
            )

        saldo_financiado = total_deuda - cuota_inicial

        # Simular cuotas
        plan_pagos = []
        if aplica_intereses and tasa_interes_mensual > 0:
            plan_pagos = self._simular_cuotas_con_interes(
                saldo_financiado,
                numero_cuotas,
                tasa_interes_mensual
            )
        else:
            plan_pagos = self._simular_cuotas_sin_interes(
                saldo_financiado,
                numero_cuotas
            )

        valor_cuota_promedio = sum(c['valor_total'] for c in plan_pagos) / len(plan_pagos)

        return {
            'total_capital': m2(total_capital),
            'total_intereses_congelados': m2(total_intereses),
            'total_deuda': m2(total_deuda),
            'cuota_inicial': m2(cuota_inicial),
            'saldo_financiado': m2(saldo_financiado),
            'numero_cuotas': numero_cuotas,
            'valor_cuota_promedio': m2(valor_cuota_promedio),
            'plan_pagos': plan_pagos
        }

    def _simular_cuotas_sin_interes(self, saldo: Decimal, num_cuotas: int) -> List[dict]:
        """Simula plan de pagos sin interés"""
        cuota_capital = (saldo / num_cuotas).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        saldo_restante = saldo
        plan = []

        for i in range(1, num_cuotas + 1):
            if i == num_cuotas:
                cuota_capital = saldo_restante

            plan.append({
                'numero_cuota': i,
                'capital': m2(cuota_capital),
                'interes': 0.0,
                'valor_total': m2(cuota_capital),
                'saldo_restante': m2(saldo_restante - cuota_capital)
            })

            saldo_restante -= cuota_capital

        return plan

    def _simular_cuotas_con_interes(
        self,
        saldo: Decimal,
        num_cuotas: int,
        tasa_mensual: Decimal
    ) -> List[dict]:
        """Simula plan de pagos con interés (amortización francesa)"""
        from decimal import Decimal as D

        r = tasa_mensual / D('100')
        factor = (D('1') + r) ** num_cuotas
        cuota_fija = (saldo * r * factor / (factor - D('1'))).quantize(
            D('0.01'), rounding=ROUND_HALF_UP
        )

        saldo_restante = saldo
        plan = []

        for i in range(1, num_cuotas + 1):
            interes = (saldo_restante * r).quantize(D('0.01'), rounding=ROUND_HALF_UP)
            capital = cuota_fija - interes

            if i == num_cuotas:
                capital = saldo_restante
                cuota_total = capital + interes
            else:
                cuota_total = cuota_fija

            plan.append({
                'numero_cuota': i,
                'capital': m2(capital),
                'interes': m2(interes),
                'valor_total': m2(cuota_total),
                'saldo_restante': m2(saldo_restante - capital)
            })

            saldo_restante -= capital

        return plan
