"""
Use Case: Eliminar catálogo contable completo por tipo_entidad
"""
import logging
from typing import Dict
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

logger = logging.getLogger(__name__)


class EliminarCatalogoContableCompletoUseCase:
    """
    Use Case para eliminar físicamente todas las cuentas de un tipo_entidad
    ADVERTENCIA: Esta operación NO es reversible
    """

    def execute(self, tipo_entidad: str) -> Dict:
        logger.warning(f"Iniciando eliminación completa de catálogo contable {tipo_entidad}")

        if tipo_entidad not in ['PUBLICA', 'EICE']:
            raise ValidationError(f"Tipo de entidad inválido: {tipo_entidad}")

        try:
            with transaction.atomic():
                count = CatalogoContable.objects.filter(tipo_entidad=tipo_entidad).count()
                CatalogoContable.objects.filter(tipo_entidad=tipo_entidad).delete()
                
                logger.info(f"Catálogo contable {tipo_entidad} eliminado: {count} cuentas")
                
                return {
                    'tipo_entidad': tipo_entidad,
                    'cuentas_eliminadas': count,
                    'mensaje': f"Catálogo {tipo_entidad} eliminado completamente ({count} cuentas)"
                }

        except Exception as e:
            logger.error(f"Error eliminando catálogo: {e}")
            raise ValidationError(f"Error en eliminación: {str(e)}")
