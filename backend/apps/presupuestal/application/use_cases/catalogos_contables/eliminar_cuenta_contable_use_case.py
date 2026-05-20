"""
Use Case: Eliminar cuenta contable individual (física)
"""
import logging
from typing import Dict
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

logger = logging.getLogger(__name__)


class EliminarCuentaContableUseCase:
    """
    Use Case para eliminar físicamente una cuenta contable
    """

    def execute(self, cuenta_id: int) -> Dict:
        logger.info(f"Eliminando cuenta contable ID: {cuenta_id}")

        try:
            cuenta = CatalogoContable.objects.get(id=cuenta_id)
        except CatalogoContable.DoesNotExist:
            raise ValidationError(f"Cuenta con ID {cuenta_id} no encontrada")

        codigo = cuenta.codigo
        tipo_entidad = cuenta.tipo_entidad

        try:
            with transaction.atomic():
                cuenta.delete()
                logger.info(f"Cuenta contable eliminada: {codigo}")

                return {
                    'codigo': codigo,
                    'tipo_entidad': tipo_entidad,
                    'mensaje': f"Cuenta {codigo} eliminada exitosamente"
                }

        except Exception as e:
            logger.error(f"Error eliminando cuenta: {e}")
            raise ValidationError(f"Error al eliminar cuenta: {str(e)}")
