"""
Use Case: Eliminar Rubro Maestro (Eliminación Física)
"""
import logging
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)

logger = logging.getLogger(__name__)


class EliminarRubroMaestroUseCase:
    """
    Use Case para eliminar físicamente un rubro de catálogo maestro

    IMPORTANTE:
    - Eliminación física (DELETE real) ya que no hay relaciones con empresas
    - Valida que no tenga rubros hijos antes de eliminar
    """

    MODEL_MAP = {
        'CCPET_INGRESOS_TERRITORIALES': CatalogoCCPETIngresos,
        'CCPET_GASTOS_TERRITORIALES': CatalogoCCPETGastos,
        'CCPET_INGRESOS_EICE': CatalogoEICEIngresos,
        'CCPET_GASTOS_EICE': CatalogoEICEGastos,
    }

    def execute(self, tipo_catalogo: str, rubro_id: int) -> bool:
        """
        Eliminar físicamente un rubro

        Args:
            tipo_catalogo: Tipo de catálogo
            rubro_id: ID del rubro a eliminar

        Returns:
            True si se eliminó exitosamente
        """
        logger.info(f"Eliminando rubro {rubro_id} de {tipo_catalogo}")

        # Obtener modelo
        model = self.MODEL_MAP.get(tipo_catalogo)
        if not model:
            raise ValidationError(f"Tipo de catálogo inválido: {tipo_catalogo}")

        # Obtener rubro
        try:
            rubro = model.objects.get(id=rubro_id)
        except model.DoesNotExist:
            raise ValidationError(f"Rubro {rubro_id} no encontrado en {tipo_catalogo}")

        # Validar que no tenga hijos
        codigo_base = rubro.codigo_completo
        tiene_hijos = model.objects.filter(
            codigo_completo__startswith=f"{codigo_base}."
        ).exists()

        if tiene_hijos:
            raise ValidationError(
                f"No se puede eliminar el rubro {codigo_base} porque tiene rubros hijos. "
                f"Elimine primero los rubros hijos."
            )

        # Eliminación física
        try:
            rubro.delete()
            logger.info(f"Rubro {rubro_id} eliminado exitosamente")
            return True

        except Exception as e:
            logger.error(f"Error eliminando rubro: {e}")
            raise ValidationError(f"Error al eliminar rubro: {str(e)}")

