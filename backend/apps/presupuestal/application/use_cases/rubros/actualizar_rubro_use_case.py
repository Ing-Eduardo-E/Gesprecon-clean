"""
Use Case: Actualizar Rubro Presupuestal
Responsabilidad: Validar y actualizar un rubro existente respetando reglas de aprobación
"""
from typing import Dict, Any
from decimal import Decimal
from django.core.exceptions import ValidationError

from ....domain.entities.rubro_entity import RubroPresupuestalEntity
from ....domain.interfaces.rubro_repository import IRubroPresupuestalRepository


class ActualizarRubroUseCase:
    """
    Use Case para actualizar un rubro presupuestal existente
    Valida permisos de edición según estado de aprobación
    """

    def __init__(self, repository: IRubroPresupuestalRepository):
        self.repository = repository

    def execute(self, rubro_id: int, data: Dict[str, Any]) -> RubroPresupuestalEntity:
        """
        Ejecuta el caso de uso de actualizar rubro

        Args:
            rubro_id: ID del rubro a actualizar
            data: Diccionario con los datos a actualizar

        Returns:
            RubroPresupuestalEntity: Entidad del rubro actualizado

        Raises:
            ValidationError: Si los datos no cumplen las reglas de negocio
        """
        # DEBUG: Ver qué datos llegan
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"🔍 ActualizarRubroUseCase - Datos recibidos para rubro {rubro_id}: {data}")
        
        # 1. Obtener rubro existente
        rubro_actual = self.repository.obtener_por_id(rubro_id)
        if not rubro_actual:
            raise ValidationError(f"No se encontró el rubro con ID {rubro_id}")

        # 2. Validar permisos de edición según aprobación
        if not rubro_actual.puede_editarse:
            raise ValidationError(
                "No se puede modificar este rubro: el presupuesto está aprobado. "
                "Solo se pueden editar rubros creados después de la aprobación."
            )

        # 3. Validar cambios en presupuesto_inicial
        if 'presupuesto_inicial' in data:
            if not rubro_actual.puede_modificar_presupuesto_inicial:
                raise ValidationError(
                    "No se puede modificar el presupuesto inicial: "
                    "el presupuesto está aprobado y este rubro fue creado antes de la aprobación."
                )

            # Validar que cuentas tipo C no tengan valor 0 en borrador
            if rubro_actual.es_cuenta_final and not rubro_actual.presupuesto_aprobado:
                nuevo_valor = Decimal(str(data['presupuesto_inicial']))
                if nuevo_valor == Decimal('0'):
                    raise ValidationError(
                        "Las cuentas tipo C no pueden tener presupuesto inicial de 0 en borrador"
                    )

        # 4. Actualizar campos permitidos
        campos_actualizables = [
            'nombre_cuenta', 'definicion', 'soporte_legal',
            'centro_costos', 'presupuesto_inicial',
            'presupuesto_actual', 'ejecutado',
            'contabilidad_1', 'contabilidad_2', 'contraloria'
        ]

        logger.info(f"📝 Campos antes de actualizar:")
        logger.info(f"   - contabilidad_1: {rubro_actual.contabilidad_1}")
        logger.info(f"   - contabilidad_2: {rubro_actual.contabilidad_2}")
        logger.info(f"   - contraloria: {rubro_actual.contraloria}")

        for campo in campos_actualizables:
            if campo in data:
                valor = data[campo]
                valor_anterior = getattr(rubro_actual, campo, None)
                # Convertir strings vacíos a None para campos opcionales
                if valor == '' and campo in ['contabilidad_1', 'contabilidad_2', 'contraloria', 'centro_costos', 'definicion', 'soporte_legal']:
                    valor = None
                setattr(rubro_actual, campo, valor)
                logger.info(f"✏️ Campo '{campo}': {valor_anterior} -> {valor}")
        
        logger.info(f"📝 Campos después de setattr:")
        logger.info(f"   - contabilidad_1: {rubro_actual.contabilidad_1}")
        logger.info(f"   - contabilidad_2: {rubro_actual.contabilidad_2}")
        logger.info(f"   - contraloria: {rubro_actual.contraloria}")

        # 5. Recalcular disponible si cambiaron valores presupuestales
        if any(campo in data for campo in ['presupuesto_actual', 'ejecutado']):
            rubro_actual.actualizar_disponible()

        # 6. Persistir cambios
        rubro_actualizado = self.repository.actualizar(rubro_actual)

        return rubro_actualizado
