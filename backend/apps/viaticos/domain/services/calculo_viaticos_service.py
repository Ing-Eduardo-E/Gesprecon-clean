"""
Servicio de dominio: Cálculo de viáticos.

Lógica pura de negocio, sin dependencias de Django.
Ref: Resolución 003/2025 Personería de Albán, Decreto 568/1996 Art. 34.
"""
from decimal import Decimal
from datetime import date
from typing import Optional

from ..entities.escala_viaticos_entity import EscalaViaticosEntity


class CalculoViaticosService:
    """Calcula los valores de una comisión de servicios."""

    FACTOR_CON_PERNOCTA = Decimal('1.00')
    FACTOR_SIN_PERNOCTA = Decimal('0.50')

    @staticmethod
    def calcular_dias(fecha_inicio: date, fecha_fin: date) -> int:
        """Calcula días de comisión (incluye ambos extremos)."""
        if fecha_fin < fecha_inicio:
            raise ValueError("La fecha fin no puede ser anterior a la fecha inicio")
        return (fecha_fin - fecha_inicio).days + 1

    @classmethod
    def obtener_factor_pernoctacion(cls, pernocta: bool) -> Decimal:
        return cls.FACTOR_CON_PERNOCTA if pernocta else cls.FACTOR_SIN_PERNOCTA

    @staticmethod
    def obtener_valor_diario(
        escala: EscalaViaticosEntity,
        salario_base: Decimal,
        tipo_destino: str,
    ) -> Decimal:
        """Busca el valor diario según escala, salario y tipo destino."""
        return escala.obtener_valor_diario(salario_base, tipo_destino)

    @classmethod
    def calcular_viatico(
        cls,
        escala: EscalaViaticosEntity,
        salario_base: Decimal,
        tipo_destino: str,
        fecha_inicio: date,
        fecha_fin: date,
        pernocta: bool,
        valor_transporte: Decimal = Decimal('0'),
    ) -> dict:
        """
        Cálculo completo de viáticos.

        Retorna dict con todos los valores calculados.
        """
        dias = cls.calcular_dias(fecha_inicio, fecha_fin)
        valor_diario = cls.obtener_valor_diario(escala, salario_base, tipo_destino)
        factor = cls.obtener_factor_pernoctacion(pernocta)
        subtotal = valor_diario * factor * dias
        total = subtotal + valor_transporte

        return {
            'dias_comision': dias,
            'valor_diario_viatico': valor_diario,
            'factor_pernoctacion': factor,
            'subtotal_viaticos': subtotal,
            'valor_transporte': valor_transporte,
            'valor_total': total,
        }

    @classmethod
    def calcular_reintegro(
        cls,
        valor_diario: Decimal,
        factor_pernoctacion: Decimal,
        dias_comision: int,
        dias_reales: int,
    ) -> Decimal:
        """
        Calcula reintegro si la comisión terminó antes de lo previsto.

        Si días_reales < días_comisión, el funcionario reintegra la diferencia.
        """
        if dias_reales >= dias_comision:
            return Decimal('0')
        dias_no_causados = dias_comision - dias_reales
        return valor_diario * factor_pernoctacion * dias_no_causados

    @classmethod
    def calcular_fecha_limite_legalizacion(
        cls,
        fecha_retorno: date,
        dias_legalizacion: int,
    ) -> date:
        """Calcula la fecha límite para legalizar la comisión."""
        from datetime import timedelta
        return fecha_retorno + timedelta(days=dias_legalizacion)
