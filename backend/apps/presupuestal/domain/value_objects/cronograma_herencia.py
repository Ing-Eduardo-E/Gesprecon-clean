"""
Value Objects para herencia de cronograma
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import List


@dataclass(frozen=True)
class ConfiguracionHerenciaCronograma:
    """
    Configuración para la herencia de cronograma de pagos

    Este value object define qué aspectos del cronograma del RP
    se heredarán hacia la OP.

    Atributos:
        heredar_fechas: Si se heredan las fechas de pago programadas
        heredar_valores: Si se heredan los valores de las cuotas
        heredar_descripciones: Si se heredan las descripciones
        heredar_configuracion_dias: Si se hereda el snapshot de configuración
        validar_suma_valores: Si se valida que la suma coincida con valor total OP
    """

    heredar_fechas: bool = True
    heredar_valores: bool = True
    heredar_descripciones: bool = True
    heredar_configuracion_dias: bool = True
    validar_suma_valores: bool = True

    def validar(self) -> None:
        """
        Validaciones de la configuración

        Raises:
            ValueError: Si la configuración no es válida
        """
        if not self.heredar_fechas and not self.heredar_valores:
            raise ValueError(
                'Debe heredar al menos fechas o valores. '
                'Una herencia sin fechas ni valores no tiene sentido.'
            )

    def __post_init__(self):
        """Validación automática al crear la instancia"""
        self.validar()


@dataclass
class ResumenHerenciaCronograma:
    """
    Resumen del proceso de herencia de cronograma

    Este objeto encapsula el resultado de una operación de herencia,
    incluyendo estadísticas y mensajes de advertencia.

    Atributos:
        total_cuotas_heredadas: Cantidad de cuotas que se heredaron
        valor_total_heredado: Suma de valores de todas las cuotas heredadas
        cuotas_creadas: Lista de IDs de las cuotas creadas
        advertencias: Lista de mensajes de advertencia (si los hay)
    """

    total_cuotas_heredadas: int
    valor_total_heredado: Decimal
    cuotas_creadas: List[int]
    advertencias: List[str]

    def tiene_advertencias(self) -> bool:
        """
        Verifica si hay advertencias en el resumen

        Returns:
            bool: True si hay advertencias
        """
        return len(self.advertencias) > 0

    def agregar_advertencia(self, mensaje: str) -> None:
        """
        Agrega una advertencia al resumen

        Args:
            mensaje: Mensaje de advertencia
        """
        self.advertencias.append(mensaje)

    def es_exitoso(self) -> bool:
        """
        Verifica si la herencia fue exitosa

        Returns:
            bool: True si se heredó al menos una cuota
        """
        return self.total_cuotas_heredadas > 0

    def __repr__(self) -> str:
        return (
            f'ResumenHerenciaCronograma('
            f'cuotas={self.total_cuotas_heredadas}, '
            f'valor_total={self.valor_total_heredado}, '
            f'advertencias={len(self.advertencias)})'
        )
