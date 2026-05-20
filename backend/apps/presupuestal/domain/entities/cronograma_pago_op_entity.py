"""
Entidad de dominio para cuotas de cronograma heredadas en OP

Esta entidad representa una cuota del cronograma del RP que fue heredada por una OP.
Es una copia inmutable del cronograma original al momento de crear la OP.
"""

from dataclasses import dataclass
from decimal import Decimal
from datetime import date
from typing import Optional


@dataclass
class CronogramaPagoOPEntity:
    """
    Entidad de dominio para cuotas de cronograma heredadas en OP

    Atributos:
        id: Identificador único de la cuota (None si no ha sido persistida)
        op_id: ID de la Obligación Presupuestal a la que pertenece
        cuota_origen_rp_id: ID de la cuota original del cronograma del RP
        numero_cuota: Número secuencial de la cuota (1, 2, 3, ...)
        valor_cuota: Valor monetario de la cuota
        porcentaje_cuota: Porcentaje que representa del total (0-100)
        descripcion: Descripción de la cuota
        fecha_pago_programada: Fecha programada para el pago
        estado: Estado actual de la cuota (PENDIENTE, PAGADA, VENCIDA, ANULADA)
        fecha_pago_real: Fecha real del pago (None si no se ha pagado)
        config_dias_laborales_snapshot: Snapshot de configuración de días laborales
        created_at: Fecha de creación del registro
    """

    # Identificación
    id: Optional[int]
    op_id: int
    cuota_origen_rp_id: int

    # Datos de la cuota (copiados del RP)
    numero_cuota: int
    valor_cuota: Decimal
    porcentaje_cuota: Decimal
    descripcion: str
    fecha_pago_programada: date

    # Estado en la OP
    estado: str  # 'PENDIENTE', 'PAGADA', 'VENCIDA', 'ANULADA'
    fecha_pago_real: Optional[date]

    # Snapshot de configuración (preservar contexto histórico)
    config_dias_laborales_snapshot: Optional[dict]

    # Auditoría
    created_at: Optional[date]

    def esta_vencida(self, fecha_actual: date) -> bool:
        """
        Verifica si la cuota está vencida

        Args:
            fecha_actual: Fecha de referencia para verificar vencimiento

        Returns:
            bool: True si la cuota está vencida, False en caso contrario
        """
        if self.estado == 'PAGADA':
            return False
        return fecha_actual > self.fecha_pago_programada

    def puede_pagarse(self) -> bool:
        """
        Verifica si la cuota puede ser pagada

        Returns:
            bool: True si la cuota está en estado que permite pago
        """
        return self.estado == 'PENDIENTE'

    def marcar_pagada(self, fecha_pago: date) -> None:
        """
        Marca la cuota como pagada

        Args:
            fecha_pago: Fecha del pago

        Raises:
            ValueError: Si la cuota no puede ser pagada
        """
        if not self.puede_pagarse():
            raise ValueError(
                f'La cuota {self.numero_cuota} no puede ser pagada. '
                f'Estado actual: {self.estado}'
            )
        self.estado = 'PAGADA'
        self.fecha_pago_real = fecha_pago

    def marcar_vencida(self) -> None:
        """Marca la cuota como vencida si corresponde"""
        if self.estado in ['PAGADA', 'ANULADA']:
            return
        self.estado = 'VENCIDA'

    def anular(self) -> None:
        """
        Anula la cuota

        Raises:
            ValueError: Si la cuota ya está pagada
        """
        if self.estado == 'PAGADA':
            raise ValueError(
                f'No se puede anular la cuota {self.numero_cuota} porque ya está pagada'
            )
        self.estado = 'ANULADA'

    def validar(self) -> None:
        """
        Valida la consistencia interna de la entidad

        Raises:
            ValueError: Si hay inconsistencias en los datos
        """
        if self.numero_cuota <= 0:
            raise ValueError('El número de cuota debe ser mayor a cero')

        if self.valor_cuota <= 0:
            raise ValueError(
                f'El valor de la cuota {self.numero_cuota} debe ser mayor a cero'
            )

        if self.porcentaje_cuota < 0 or self.porcentaje_cuota > 100:
            raise ValueError(
                f'El porcentaje de la cuota {self.numero_cuota} debe estar entre 0 y 100'
            )

        if self.estado not in ['PENDIENTE', 'PAGADA', 'VENCIDA', 'ANULADA']:
            raise ValueError(f'Estado inválido: {self.estado}')

        if self.estado == 'PAGADA' and not self.fecha_pago_real:
            raise ValueError(
                f'La cuota {self.numero_cuota} está marcada como PAGADA '
                f'pero no tiene fecha de pago real'
            )

    def __repr__(self) -> str:
        return (
            f'CronogramaPagoOPEntity(id={self.id}, op_id={self.op_id}, '
            f'numero_cuota={self.numero_cuota}, valor={self.valor_cuota}, '
            f'estado={self.estado})'
        )
