"""
Interfaz del repositorio para cronogramas de pago de OP

Define el contrato que debe cumplir cualquier implementación
del repositorio de cronogramas de OP.
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity


class ICronogramaPagoOPRepository(ABC):
    """
    Interfaz del repositorio para cronogramas de pago de OP

    Esta interfaz define las operaciones de persistencia para
    los cronogramas heredados en las Obligaciones Presupuestales.

    Siguiendo los principios de Clean Architecture, la capa de dominio
    define esta interfaz, y la capa de infraestructura la implementa.
    """

    @abstractmethod
    def crear(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """
        Crea una nueva cuota en el cronograma de la OP

        Args:
            cuota: Entidad de cuota a crear

        Returns:
            CronogramaPagoOPEntity: La cuota creada con su ID asignado

        Raises:
            Exception: Si hay error en la persistencia
        """
        pass

    @abstractmethod
    def crear_lote(self, cuotas: List[CronogramaPagoOPEntity]) -> List[CronogramaPagoOPEntity]:
        """
        Crea múltiples cuotas en una sola transacción

        Este método debe ser atómico: o se crean todas las cuotas
        o no se crea ninguna.

        Args:
            cuotas: Lista de cuotas a crear

        Returns:
            List[CronogramaPagoOPEntity]: Las cuotas creadas con sus IDs asignados

        Raises:
            Exception: Si hay error en la persistencia
        """
        pass

    @abstractmethod
    def obtener_por_op(self, op_id: int) -> List[CronogramaPagoOPEntity]:
        """
        Obtiene todas las cuotas de una OP

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            List[CronogramaPagoOPEntity]: Lista de cuotas ordenadas por numero_cuota
        """
        pass

    @abstractmethod
    def obtener_por_id(self, cuota_id: int) -> Optional[CronogramaPagoOPEntity]:
        """
        Obtiene una cuota por su ID

        Args:
            cuota_id: ID de la cuota

        Returns:
            Optional[CronogramaPagoOPEntity]: La cuota si existe, None en caso contrario
        """
        pass

    @abstractmethod
    def actualizar(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """
        Actualiza una cuota existente

        Args:
            cuota: Entidad de cuota con los datos actualizados

        Returns:
            CronogramaPagoOPEntity: La cuota actualizada

        Raises:
            Exception: Si la cuota no existe o hay error en la persistencia
        """
        pass

    @abstractmethod
    def eliminar_por_op(self, op_id: int) -> int:
        """
        Elimina todas las cuotas de una OP

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            int: Número de cuotas eliminadas
        """
        pass

    @abstractmethod
    def contar_por_op(self, op_id: int) -> int:
        """
        Cuenta las cuotas de una OP

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            int: Número de cuotas
        """
        pass

    @abstractmethod
    def obtener_por_estado(self, op_id: int, estado: str) -> List[CronogramaPagoOPEntity]:
        """
        Obtiene cuotas de una OP filtradas por estado

        Args:
            op_id: ID de la Obligación Presupuestal
            estado: Estado de las cuotas (PENDIENTE, PAGADA, VENCIDA, ANULADA)

        Returns:
            List[CronogramaPagoOPEntity]: Lista de cuotas con el estado especificado
        """
        pass

    @abstractmethod
    def existe_cronograma(self, op_id: int) -> bool:
        """
        Verifica si una OP tiene cronograma heredado

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            bool: True si la OP tiene al menos una cuota, False en caso contrario
        """
        pass
