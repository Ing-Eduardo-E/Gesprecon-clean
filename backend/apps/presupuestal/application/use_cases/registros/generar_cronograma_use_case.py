"""
Use case: Generar Cronograma de Pagos

Genera un cronograma automático de pagos para un RP
"""

from decimal import Decimal
from datetime import timedelta
from typing import List, Dict, Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    CronogramaPago,
)
from apps.autenticacion.models import Usuario


class GenerarCronogramaUseCase:
    """
    Use case para generar cronograma de pagos

    Genera cuotas de pago basado en:
    - Valor total del contrato
    - Número de cuotas
    - Fechas de pago
    """

    @staticmethod
    @transaction.atomic
    def ejecutar(
        rp_id: int,
        usuario: Usuario,
        numero_cuotas: int,
        porcentajes: List[float],
        fechas_pago: List[Any],
        descripciones: List[str] = None,
    ) -> List[CronogramaPago]:
        """
        Generar cronograma de pagos

        Args:
            rp_id: ID del RP
            usuario: Usuario que genera
            numero_cuotas: Número de cuotas
            porcentajes: Lista de porcentajes por cuota
            fechas_pago: Lista de fechas de pago
            descripciones: Descripciones de cada cuota

        Returns:
            List[CronogramaPago]: Las cuotas generadas

        Raises:
            ValidationError: Si hay error en validaciones
        """

        try:
            rp = RegistroPresupuestal.objects.get(
                pk=rp_id,
                empresa=usuario.empresa
            )
        except RegistroPresupuestal.DoesNotExist:
            raise ValidationError('RP no encontrado')

        # Validaciones
        if numero_cuotas <= 0:
            raise ValidationError('Número de cuotas debe ser mayor a cero')

        if len(porcentajes) != numero_cuotas:
            raise ValidationError('Número de porcentajes debe coincidir con número de cuotas')

        if len(fechas_pago) != numero_cuotas:
            raise ValidationError('Número de fechas debe coincidir con número de cuotas')

        # Validar que porcentajes sumen 100
        total_porcentaje = sum(porcentajes)
        if abs(total_porcentaje - 100.0) > 0.01:
            raise ValidationError(f'Porcentajes deben sumar 100%. Total: {total_porcentaje}%')

        # Generar cronograma
        cuotas = []
        for i in range(numero_cuotas):
            porcentaje = Decimal(str(porcentajes[i]))
            valor_cuota = (rp.valor_contrato * porcentaje) / Decimal('100')
            descripcion = descripciones[i] if descripciones else f'Cuota {i+1}'

            cuota = CronogramaPago.objects.create(
                rp=rp,
                numero_cuota=i + 1,
                valor_cuota=valor_cuota,
                porcentaje_cuota=porcentaje,
                descripcion=descripcion,
                fecha_pago_programada=fechas_pago[i],
                created_by=usuario
            )
            cuotas.append(cuota)

        # Marcar RP como con cronograma
        rp.tiene_cronograma = True
        rp.save()

        return cuotas

    @staticmethod
    @transaction.atomic
    def generar_automatico(
        rp_id: int,
        usuario: Usuario,
        numero_cuotas: int = 12,
    ) -> List[CronogramaPago]:
        """
        Generar cronograma automático (cuotas iguales mensuales)

        Args:
            rp_id: ID del RP
            usuario: Usuario que genera
            numero_cuotas: Número de cuotas (default: 12)

        Returns:
            List[CronogramaPago]: Las cuotas generadas
        """

        try:
            rp = RegistroPresupuestal.objects.get(
                pk=rp_id,
                empresa=usuario.empresa
            )
        except RegistroPresupuestal.DoesNotExist:
            raise ValidationError('RP no encontrado')

        # Calcular valores
        porcentaje_cuota = Decimal('100') / Decimal(str(numero_cuotas))
        valor_cuota = rp.valor_contrato / Decimal(str(numero_cuotas))

        # Generar fechas
        fecha_inicio = rp.fecha_inicio_contrato
        duracion_dias = (rp.fecha_fin_contrato - rp.fecha_inicio_contrato).days
        dias_por_cuota = duracion_dias // numero_cuotas

        # Generar cuotas
        cuotas = []
        for i in range(numero_cuotas):
            fecha_pago = fecha_inicio + timedelta(days=dias_por_cuota * (i + 1))

            cuota = CronogramaPago.objects.create(
                rp=rp,
                numero_cuota=i + 1,
                valor_cuota=valor_cuota,
                porcentaje_cuota=porcentaje_cuota,
                descripcion=f'Cuota {i+1} de {numero_cuotas}',
                fecha_pago_programada=fecha_pago,
                created_by=usuario
            )
            cuotas.append(cuota)

        # Marcar RP como con cronograma
        rp.tiene_cronograma = True
        rp.save()

        return cuotas
