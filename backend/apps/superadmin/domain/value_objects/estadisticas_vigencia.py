"""
Value Object: Estadísticas de Vigencias
Sistema de Gestión Presupuestal - GESPRECON
Clean Architecture - Domain Layer

Value Object inmutable que representa estadísticas agregadas de vigencias
"""
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class EstadisticasVigencia:
    """
    Value Object para estadísticas de vigencias de una empresa

    Representa métricas agregadas sobre las vigencias fiscales,
    útil para dashboards y reportes.

    Attributes:
        total_vigencias: Total de vigencias creadas
        vigencias_abiertas: Cantidad de vigencias ABIERTA (debe ser 0 o 1)
        vigencias_cerradas: Cantidad de vigencias CERRADA
        vigencias_futuras: Cantidad de vigencias FUTURA (debe ser 0 o 1)
        vigencias_con_rezago: Cantidad de vigencias cerradas con RP o CPP pendientes
        anios_cubiertos: Lista de años con vigencia (ordenada DESC)
        anio_actual: Año de la vigencia ABIERTA (None si no hay abierta)
        tiene_vigencia_futura: True si existe vigencia FUTURA
        anio_vigencia_futura: Año de la vigencia futura (None si no existe)
    """

    total_vigencias: int
    vigencias_abiertas: int
    vigencias_cerradas: int
    vigencias_futuras: int
    vigencias_con_rezago: int
    anios_cubiertos: List[int]
    anio_actual: int | None = None
    tiene_vigencia_futura: bool = False
    anio_vigencia_futura: int | None = None

    def __post_init__(self):
        """Validaciones del Value Object"""
        if self.vigencias_abiertas > 1:
            raise ValueError('No puede haber más de una vigencia ABIERTA')

        if self.vigencias_futuras > 1:
            raise ValueError('No puede haber más de una vigencia FUTURA')

        suma = self.vigencias_abiertas + self.vigencias_cerradas + self.vigencias_futuras
        if suma != self.total_vigencias:
            raise ValueError('La suma de vigencias por estado debe ser igual al total')

        if self.vigencias_con_rezago > self.vigencias_cerradas:
            raise ValueError('Las vigencias con rezago no pueden exceder las cerradas')

        if self.vigencias_abiertas == 1 and self.anio_actual is None:
            raise ValueError('Si hay vigencia abierta, anio_actual debe estar definido')

        if self.tiene_vigencia_futura and self.anio_vigencia_futura is None:
            raise ValueError('Si tiene_vigencia_futura es True, anio_vigencia_futura debe estar definido')

    @property
    def tiene_vigencia_activa(self) -> bool:
        """Indica si la empresa tiene una vigencia activa (ABIERTA)"""
        return self.vigencias_abiertas == 1

    @property
    def puede_crear_vigencia_futura(self) -> bool:
        """
        Indica si se puede crear una vigencia futura

        Condiciones:
        - Debe tener vigencia activa (ABIERTA)
        - No debe tener ya una vigencia FUTURA
        """
        return self.tiene_vigencia_activa and not self.tiene_vigencia_futura

    @property
    def puede_cerrar_vigencia_actual(self) -> bool:
        """
        Indica si se puede cerrar la vigencia actual

        Condición: Debe existir vigencia ABIERTA
        """
        return self.tiene_vigencia_activa

    @property
    def anios_historicos(self) -> List[int]:
        """
        Retorna años históricos (años con vigencia CERRADA)

        Returns:
            Lista de años menores al año actual (ordenada DESC)
        """
        if not self.anio_actual:
            return self.anios_cubiertos

        return [anio for anio in self.anios_cubiertos if anio < self.anio_actual]

    def __str__(self) -> str:
        """Representación en string"""
        return (
            f"EstadisticasVigencia("
            f"total={self.total_vigencias}, "
            f"actual={self.anio_actual}, "
            f"rezago={self.vigencias_con_rezago}"
            f")"
        )
