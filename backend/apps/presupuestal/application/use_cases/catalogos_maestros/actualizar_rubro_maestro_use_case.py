"""
Use Case: Actualizar Rubro Maestro Individual
"""
import logging
from typing import Dict, Any
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)

logger = logging.getLogger(__name__)


class ActualizarRubroMaestroUseCase:
    """
    Use Case para actualizar un rubro individual en catálogo maestro

    RESTRICCIONES:
    - No se puede cambiar el código (solo nombre, tipo, estado)
    - No se puede cambiar el nivel (alteraría jerarquía)
    """

    MODEL_MAP = {
        'CCPET_INGRESOS_TERRITORIALES': CatalogoCCPETIngresos,
        'CCPET_GASTOS_TERRITORIALES': CatalogoCCPETGastos,
        'CCPET_INGRESOS_EICE': CatalogoEICEIngresos,
        'CCPET_GASTOS_EICE': CatalogoEICEGastos,
    }

    def execute(self, tipo_catalogo: str, rubro_id: int, data: Dict[str, Any]):
        """
        Actualizar rubro existente

        Args:
            tipo_catalogo: Tipo de catálogo
            rubro_id: ID del rubro a actualizar
            data: Datos a actualizar

        Returns:
            Instancia del modelo actualizado
        """
        logger.info(f"Actualizando rubro {rubro_id} en {tipo_catalogo}")

        # Obtener modelo
        model = self.MODEL_MAP.get(tipo_catalogo)
        if not model:
            raise ValidationError(f"Tipo de catálogo inválido: {tipo_catalogo}")

        # Obtener rubro
        try:
            rubro = model.objects.get(id=rubro_id)
        except model.DoesNotExist:
            raise ValidationError(f"Rubro {rubro_id} no encontrado en {tipo_catalogo}")

        # Actualizar campos permitidos
        campos_actualizables = ['nombre_cuenta', 'tipo']

        for campo in campos_actualizables:
            if campo in data:
                setattr(rubro, campo, data[campo])

        # Guardar
        try:
            rubro.save()
            logger.info(f"Rubro {rubro_id} actualizado exitosamente")
            return rubro

        except Exception as e:
            logger.error(f"Error actualizando rubro: {e}")
            raise ValidationError(f"Error al actualizar rubro: {str(e)}")

