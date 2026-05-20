"""
Mapper para convertir entre entidades de dominio y modelos de infraestructura

Este mapper implementa el patrón Data Mapper para convertir entre:
- CronogramaPagoOPEntity (dominio) ↔ CronogramaPagoOP (infraestructura)
"""

from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity
from apps.presupuestal.infrastructure.models.op.cronograma_op_model import CronogramaPagoOP


class CronogramaPagoOPMapper:
    """
    Mapper para convertir entre entidades de dominio y modelos de infraestructura

    Separa las responsabilidades de dominio (lógica de negocio) de
    infraestructura (persistencia).

    Ejemplo:
        >>> mapper = CronogramaPagoOPMapper()
        >>> entity = mapper.to_entity(model)
        >>> model = mapper.to_model(entity)
    """

    @staticmethod
    def to_entity(model: CronogramaPagoOP) -> CronogramaPagoOPEntity:
        """
        Convierte un modelo Django a entidad de dominio

        Args:
            model: Modelo Django CronogramaPagoOP

        Returns:
            CronogramaPagoOPEntity: Entidad de dominio

        Ejemplo:
            >>> model = CronogramaPagoOP.objects.get(id=1)
            >>> entity = CronogramaPagoOPMapper.to_entity(model)
            >>> print(entity.numero_cuota)
        """
        return CronogramaPagoOPEntity(
            id=model.id,
            op_id=model.op_id,
            cuota_origen_rp_id=model.cuota_origen_rp_id,
            numero_cuota=model.numero_cuota,
            valor_cuota=model.valor_cuota,
            porcentaje_cuota=model.porcentaje_cuota,
            descripcion=model.descripcion or '',
            fecha_pago_programada=model.fecha_pago_programada,
            estado=model.estado,
            fecha_pago_real=model.fecha_pago_real,
            config_dias_laborales_snapshot=model.config_dias_laborales_snapshot,
            created_at=model.created_at.date() if model.created_at else None
        )

    @staticmethod
    def to_model(entity: CronogramaPagoOPEntity) -> CronogramaPagoOP:
        """
        Convierte una entidad de dominio a modelo Django

        Args:
            entity: Entidad de dominio CronogramaPagoOPEntity

        Returns:
            CronogramaPagoOP: Modelo Django

        Nota:
            El modelo retornado NO está guardado en la base de datos.
            Debe llamarse .save() para persistirlo.

        Ejemplo:
            >>> entity = CronogramaPagoOPEntity(...)
            >>> model = CronogramaPagoOPMapper.to_model(entity)
            >>> model.save()
        """
        return CronogramaPagoOP(
            id=entity.id,
            op_id=entity.op_id,
            cuota_origen_rp_id=entity.cuota_origen_rp_id,
            numero_cuota=entity.numero_cuota,
            valor_cuota=entity.valor_cuota,
            porcentaje_cuota=entity.porcentaje_cuota,
            descripcion=entity.descripcion,
            fecha_pago_programada=entity.fecha_pago_programada,
            estado=entity.estado,
            fecha_pago_real=entity.fecha_pago_real,
            config_dias_laborales_snapshot=entity.config_dias_laborales_snapshot
        )

    @staticmethod
    def update_model(model: CronogramaPagoOP, entity: CronogramaPagoOPEntity) -> CronogramaPagoOP:
        """
        Actualiza un modelo existente con datos de la entidad

        Args:
            model: Modelo Django existente
            entity: Entidad con los datos actualizados

        Returns:
            CronogramaPagoOP: Modelo actualizado (no guardado)

        Nota:
            El modelo retornado NO está guardado en la base de datos.
            Debe llamarse .save() para persistir los cambios.

        Ejemplo:
            >>> model = CronogramaPagoOP.objects.get(id=1)
            >>> entity.estado = 'PAGADA'
            >>> model = CronogramaPagoOPMapper.update_model(model, entity)
            >>> model.save()
        """
        model.numero_cuota = entity.numero_cuota
        model.valor_cuota = entity.valor_cuota
        model.porcentaje_cuota = entity.porcentaje_cuota
        model.descripcion = entity.descripcion
        model.fecha_pago_programada = entity.fecha_pago_programada
        model.estado = entity.estado
        model.fecha_pago_real = entity.fecha_pago_real
        model.config_dias_laborales_snapshot = entity.config_dias_laborales_snapshot
        return model
