"""
Implementación del repositorio para cronogramas de pago de OP

Este repositorio implementa la interfaz definida en la capa de dominio,
proporcionando las operaciones de persistencia mediante Django ORM.
"""

from typing import List, Optional
from django.db import transaction

from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity
from apps.presupuestal.domain.interfaces.cronograma_op_repository import ICronogramaPagoOPRepository
from apps.presupuestal.infrastructure.models.op.cronograma_op_model import CronogramaPagoOP
from apps.presupuestal.infrastructure.mappers.cronograma_op_mapper import CronogramaPagoOPMapper


class CronogramaPagoOPRepository(ICronogramaPagoOPRepository):
    """
    Implementación del repositorio para cronogramas de pago de OP

    Esta clase implementa las operaciones de persistencia definidas
    en la interfaz del dominio, utilizando Django ORM como tecnología
    de persistencia.

    Características:
    - Transacciones atómicas en operaciones críticas
    - Manejo de errores consistente
    - Conversión automática entre entidades y modelos

    Ejemplo:
        >>> repository = CronogramaPagoOPRepository()
        >>> cuotas = repository.obtener_por_op(op_id=1)
        >>> print(f"OP tiene {len(cuotas)} cuotas")
    """

    def __init__(self):
        """Inicializa el repositorio con su mapper"""
        self.mapper = CronogramaPagoOPMapper()

    @transaction.atomic
    def crear(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """
        Crea una nueva cuota en el cronograma de la OP

        Args:
            cuota: Entidad de cuota a crear

        Returns:
            CronogramaPagoOPEntity: La cuota creada con su ID asignado

        Raises:
            Exception: Si hay error en la persistencia

        Ejemplo:
            >>> cuota = CronogramaPagoOPEntity(...)
            >>> cuota_guardada = repository.crear(cuota)
            >>> print(f"Cuota creada con ID: {cuota_guardada.id}")
        """
        model = self.mapper.to_model(cuota)
        model.save()
        return self.mapper.to_entity(model)

    @transaction.atomic
    def crear_lote(self, cuotas: List[CronogramaPagoOPEntity]) -> List[CronogramaPagoOPEntity]:
        """
        Crea múltiples cuotas en una sola transacción

        Este método es atómico: o se crean todas las cuotas o no se crea ninguna.
        Utiliza bulk_create para optimizar el rendimiento.

        Args:
            cuotas: Lista de cuotas a crear

        Returns:
            List[CronogramaPagoOPEntity]: Las cuotas creadas con sus IDs asignados

        Raises:
            Exception: Si hay error en la persistencia

        Ejemplo:
            >>> cuotas = [CronogramaPagoOPEntity(...), CronogramaPagoOPEntity(...)]
            >>> cuotas_guardadas = repository.crear_lote(cuotas)
            >>> print(f"Se crearon {len(cuotas_guardadas)} cuotas")
        """
        models = [self.mapper.to_model(cuota) for cuota in cuotas]

        # bulk_create retorna los modelos con sus IDs asignados
        created_models = CronogramaPagoOP.objects.bulk_create(models)

        return [self.mapper.to_entity(model) for model in created_models]

    def obtener_por_op(self, op_id: int) -> List[CronogramaPagoOPEntity]:
        """
        Obtiene todas las cuotas de una OP

        Las cuotas se retornan ordenadas por numero_cuota.

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            List[CronogramaPagoOPEntity]: Lista de cuotas ordenadas

        Ejemplo:
            >>> cuotas = repository.obtener_por_op(op_id=1)
            >>> for cuota in cuotas:
            ...     print(f"Cuota {cuota.numero_cuota}: ${cuota.valor_cuota}")
        """
        models = CronogramaPagoOP.objects.filter(op_id=op_id).order_by('numero_cuota')
        return [self.mapper.to_entity(model) for model in models]

    def obtener_por_id(self, cuota_id: int) -> Optional[CronogramaPagoOPEntity]:
        """
        Obtiene una cuota por su ID

        Args:
            cuota_id: ID de la cuota

        Returns:
            Optional[CronogramaPagoOPEntity]: La cuota si existe, None en caso contrario

        Ejemplo:
            >>> cuota = repository.obtener_por_id(cuota_id=1)
            >>> if cuota:
            ...     print(f"Cuota encontrada: {cuota.numero_cuota}")
            ... else:
            ...     print("Cuota no encontrada")
        """
        try:
            model = CronogramaPagoOP.objects.get(id=cuota_id)
            return self.mapper.to_entity(model)
        except CronogramaPagoOP.DoesNotExist:
            return None

    @transaction.atomic
    def actualizar(self, cuota: CronogramaPagoOPEntity) -> CronogramaPagoOPEntity:
        """
        Actualiza una cuota existente

        Args:
            cuota: Entidad de cuota con los datos actualizados

        Returns:
            CronogramaPagoOPEntity: La cuota actualizada

        Raises:
            CronogramaPagoOP.DoesNotExist: Si la cuota no existe

        Ejemplo:
            >>> cuota = repository.obtener_por_id(1)
            >>> cuota.estado = 'PAGADA'
            >>> cuota_actualizada = repository.actualizar(cuota)
            >>> print(f"Estado actualizado: {cuota_actualizada.estado}")
        """
        model = CronogramaPagoOP.objects.get(id=cuota.id)
        model = self.mapper.update_model(model, cuota)
        model.save()
        return self.mapper.to_entity(model)

    @transaction.atomic
    def eliminar_por_op(self, op_id: int) -> int:
        """
        Elimina todas las cuotas de una OP

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            int: Número de cuotas eliminadas

        Ejemplo:
            >>> eliminadas = repository.eliminar_por_op(op_id=1)
            >>> print(f"Se eliminaron {eliminadas} cuotas")
        """
        deleted_count, _ = CronogramaPagoOP.objects.filter(op_id=op_id).delete()
        return deleted_count

    def contar_por_op(self, op_id: int) -> int:
        """
        Cuenta las cuotas de una OP

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            int: Número de cuotas

        Ejemplo:
            >>> total = repository.contar_por_op(op_id=1)
            >>> print(f"La OP tiene {total} cuotas")
        """
        return CronogramaPagoOP.objects.filter(op_id=op_id).count()

    def obtener_por_estado(self, op_id: int, estado: str) -> List[CronogramaPagoOPEntity]:
        """
        Obtiene cuotas de una OP filtradas por estado

        Args:
            op_id: ID de la Obligación Presupuestal
            estado: Estado de las cuotas (PENDIENTE, PAGADA, VENCIDA, ANULADA)

        Returns:
            List[CronogramaPagoOPEntity]: Lista de cuotas con el estado especificado

        Ejemplo:
            >>> pendientes = repository.obtener_por_estado(op_id=1, estado='PENDIENTE')
            >>> print(f"Cuotas pendientes: {len(pendientes)}")
        """
        models = CronogramaPagoOP.objects.filter(
            op_id=op_id,
            estado=estado
        ).order_by('numero_cuota')

        return [self.mapper.to_entity(model) for model in models]

    def existe_cronograma(self, op_id: int) -> bool:
        """
        Verifica si una OP tiene cronograma heredado

        Args:
            op_id: ID de la Obligación Presupuestal

        Returns:
            bool: True si la OP tiene al menos una cuota, False en caso contrario

        Ejemplo:
            >>> if repository.existe_cronograma(op_id=1):
            ...     print("La OP tiene cronograma heredado")
        """
        return CronogramaPagoOP.objects.filter(op_id=op_id).exists()
