"""
Use Case: Eliminar Rubro Presupuestal
Responsabilidad: Validar y eliminar un rubro respetando reglas de aprobación
"""
from django.core.exceptions import ValidationError

from ....domain.interfaces.rubro_repository import IRubroPresupuestalRepository


class EliminarRubroUseCase:
    """
    Use Case para eliminar un rubro presupuestal
    Valida permisos de eliminación según estado de aprobación
    """

    def __init__(self, repository: IRubroPresupuestalRepository):
        self.repository = repository

    def execute(self, rubro_id: int) -> bool:
        """
        Ejecuta el caso de uso de eliminar rubro

        Args:
            rubro_id: ID del rubro a eliminar

        Returns:
            bool: True si se eliminó correctamente

        Raises:
            ValidationError: Si el rubro no puede ser eliminado
        """
        # 1. Obtener rubro existente
        rubro = self.repository.obtener_por_id(rubro_id)
        if not rubro:
            raise ValidationError(f"No se encontró el rubro con ID {rubro_id}")

        # 2. Validar permisos de eliminación
        if not rubro.puede_eliminarse:
            raise ValidationError(
                "No se puede eliminar este rubro: el presupuesto está aprobado. "
                "Solo se pueden eliminar rubros creados después de la aprobación."
            )

        # 3. Validar que no tenga ejecución presupuestal
        if rubro.ejecutado > 0:
            raise ValidationError(
                f"No se puede eliminar el rubro '{rubro.codigo_completo}': "
                f"tiene ejecución presupuestal asociada (${rubro.ejecutado:,.2f})"
            )

        # 4. Validar que no tenga rubros hijos dependientes
        tiene_hijos, cantidad_hijos = self.repository.tiene_hijos(rubro_id)
        if tiene_hijos:
            raise ValidationError(
                f"No se puede eliminar el rubro '{rubro.codigo_completo}': "
                f"tiene {cantidad_hijos} rubro(s) dependiente(s). "
                f"Debe eliminar primero los rubros hijos antes de eliminar este rubro padre."
            )

        # 5. Eliminar usando el repositorio
        eliminado = self.repository.eliminar(rubro_id)

        if not eliminado:
            raise ValidationError(f"No se pudo eliminar el rubro con ID {rubro_id}")

        return eliminado
