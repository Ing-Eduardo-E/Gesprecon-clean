"""
Validador de reglas de negocio para herencia de cronogramas

Este módulo contiene las validaciones de dominio que aseguran la integridad
de los cronogramas heredados desde RP hacia OP.
"""

from decimal import Decimal
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity
    from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import CronogramaPago


class CronogramaHerenciaValidator:
    """
    Validador de reglas de negocio para herencia de cronogramas

    Este validador implementa las reglas de negocio que garantizan
    la integridad y consistencia de los cronogramas heredados.
    """

    @staticmethod
    def validar_suma_valores(
        cuotas: List['CronogramaPagoOPEntity'],
        valor_total_op: Decimal,
        tolerancia: Decimal = Decimal('0.01')
    ) -> None:
        """
        Valida que la suma de valores de cuotas coincida con el valor total de la OP

        Args:
            cuotas: Lista de cuotas heredadas
            valor_total_op: Valor total de la OP
            tolerancia: Tolerancia permitida en la diferencia (default: 0.01)

        Raises:
            ValueError: Si la suma no coincide dentro de la tolerancia
        """
        if not cuotas:
            raise ValueError('La lista de cuotas está vacía')

        suma_cuotas = sum(cuota.valor_cuota for cuota in cuotas)
        diferencia = abs(suma_cuotas - valor_total_op)

        if diferencia > tolerancia:
            raise ValueError(
                f'La suma de valores de cuotas ({suma_cuotas}) no coincide con '
                f'el valor total de la OP ({valor_total_op}). '
                f'Diferencia: {diferencia}. '
                f'Tolerancia permitida: {tolerancia}'
            )

    @staticmethod
    def validar_numero_cuotas(cuotas: List['CronogramaPagoOPEntity']) -> None:
        """
        Valida que los números de cuota sean consecutivos y únicos

        Los números de cuota deben ser consecutivos empezando desde 1.
        No puede haber duplicados ni saltos en la secuencia.

        Args:
            cuotas: Lista de cuotas a validar

        Raises:
            ValueError: Si los números de cuota no son válidos
        """
        if not cuotas:
            raise ValueError('Debe haber al menos una cuota')

        numeros = [cuota.numero_cuota for cuota in cuotas]

        # Verificar duplicados
        if len(numeros) != len(set(numeros)):
            duplicados = [n for n in set(numeros) if numeros.count(n) > 1]
            raise ValueError(
                f'Números de cuota duplicados detectados: {duplicados}'
            )

        # Verificar consecutivos desde 1
        numeros_ordenados = sorted(numeros)
        esperados = list(range(1, len(numeros) + 1))

        if numeros_ordenados != esperados:
            raise ValueError(
                f'Los números de cuota deben ser consecutivos desde 1. '
                f'Se esperaba: {esperados}, pero se encontró: {numeros_ordenados}'
            )

    @staticmethod
    def validar_fechas_cronologicas(cuotas: List['CronogramaPagoOPEntity']) -> None:
        """
        Valida que las fechas de pago sean cronológicas

        Las fechas de pago deben estar en orden ascendente según
        el número de cuota.

        Args:
            cuotas: Lista de cuotas a validar

        Raises:
            ValueError: Si las fechas no están en orden cronológico
        """
        if not cuotas:
            return

        cuotas_ordenadas = sorted(cuotas, key=lambda c: c.numero_cuota)

        for i in range(len(cuotas_ordenadas) - 1):
            fecha_actual = cuotas_ordenadas[i].fecha_pago_programada
            fecha_siguiente = cuotas_ordenadas[i + 1].fecha_pago_programada

            if fecha_actual >= fecha_siguiente:
                raise ValueError(
                    f'La cuota {cuotas_ordenadas[i].numero_cuota} tiene fecha '
                    f'{fecha_actual} que no es anterior a la cuota '
                    f'{cuotas_ordenadas[i + 1].numero_cuota} ({fecha_siguiente}). '
                    f'Las fechas deben estar en orden cronológico.'
                )

    @staticmethod
    def validar_valores_positivos(cuotas: List['CronogramaPagoOPEntity']) -> None:
        """
        Valida que todos los valores sean positivos

        Args:
            cuotas: Lista de cuotas a validar

        Raises:
            ValueError: Si algún valor no es positivo
        """
        for cuota in cuotas:
            if cuota.valor_cuota <= 0:
                raise ValueError(
                    f'La cuota {cuota.numero_cuota} tiene valor no positivo: '
                    f'{cuota.valor_cuota}. Todos los valores deben ser mayores a cero.'
                )

    @staticmethod
    def validar_porcentajes(cuotas: List['CronogramaPagoOPEntity'],
                           tolerancia: Decimal = Decimal('0.01')) -> None:
        """
        Valida que los porcentajes sumen 100%

        Args:
            cuotas: Lista de cuotas a validar
            tolerancia: Tolerancia permitida (default: 0.01)

        Raises:
            ValueError: Si la suma de porcentajes no es 100
        """
        suma_porcentajes = sum(cuota.porcentaje_cuota for cuota in cuotas)
        diferencia = abs(suma_porcentajes - Decimal('100'))

        if diferencia > tolerancia:
            raise ValueError(
                f'La suma de porcentajes de cuotas ({suma_porcentajes}%) debe ser 100%. '
                f'Diferencia: {diferencia}%. '
                f'Tolerancia permitida: {tolerancia}%'
            )

    @staticmethod
    def validar_herencia_completa(
        cuotas_rp: List['CronogramaPago'],
        cuotas_op: List['CronogramaPagoOPEntity']
    ) -> None:
        """
        Valida que todas las cuotas del RP estén reflejadas en la OP

        Args:
            cuotas_rp: Cuotas originales del RP
            cuotas_op: Cuotas heredadas en la OP

        Raises:
            ValueError: Si no se heredaron todas las cuotas
        """
        if len(cuotas_rp) != len(cuotas_op):
            raise ValueError(
                f'El número de cuotas del RP ({len(cuotas_rp)}) no coincide con '
                f'el número de cuotas heredadas en la OP ({len(cuotas_op)}). '
                f'Deben heredarse todas las cuotas del cronograma.'
            )

    @staticmethod
    def validar_todas(
        cuotas: List['CronogramaPagoOPEntity'],
        valor_total_op: Decimal,
        cuotas_rp: List['CronogramaPago'] = None
    ) -> None:
        """
        Ejecuta todas las validaciones en secuencia

        Args:
            cuotas: Cuotas heredadas a validar
            valor_total_op: Valor total de la OP
            cuotas_rp: Cuotas originales del RP (opcional)

        Raises:
            ValueError: Si alguna validación falla
        """
        CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)
        CronogramaHerenciaValidator.validar_valores_positivos(cuotas)
        CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)
        CronogramaHerenciaValidator.validar_suma_valores(cuotas, valor_total_op)
        CronogramaHerenciaValidator.validar_porcentajes(cuotas)

        if cuotas_rp:
            CronogramaHerenciaValidator.validar_herencia_completa(cuotas_rp, cuotas)
