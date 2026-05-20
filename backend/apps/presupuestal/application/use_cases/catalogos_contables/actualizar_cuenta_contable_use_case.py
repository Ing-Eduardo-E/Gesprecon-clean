"""
Use Case: Actualizar cuenta contable existente
"""
import logging
from typing import Dict
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

logger = logging.getLogger(__name__)


class ActualizarCuentaContableUseCase:
    """
    Use Case para actualizar una cuenta contable existente
    Retorna el objeto CatalogoContable actualizado
    """

    def execute(self, cuenta_id: int, data: Dict) -> CatalogoContable:
        logger.info(f"Actualizando cuenta contable ID: {cuenta_id} con datos: {data}")

        try:
            cuenta = CatalogoContable.objects.get(id=cuenta_id)
            logger.info(f"Cuenta encontrada: {cuenta.codigo} - {cuenta.denominacion}")
        except CatalogoContable.DoesNotExist:
            raise ValidationError(f"Cuenta con ID {cuenta_id} no encontrada")

        try:
            with transaction.atomic():
                # Actualizar campos permitidos
                campos_actualizados = []
                
                if 'denominacion' in data:
                    cuenta.denominacion = data['denominacion']
                    campos_actualizados.append(f"denominacion={data['denominacion']}")
                
                if 'naturaleza' in data:
                    cuenta.naturaleza = data['naturaleza']
                    campos_actualizados.append(f"naturaleza={data['naturaleza']}")
                
                if 'descripcion' in data:
                    cuenta.descripcion = data['descripcion']
                    campos_actualizados.append(f"descripcion={data.get('descripcion', '')[:50]}...")

                logger.info(f"Guardando cambios: {', '.join(campos_actualizados)}")
                cuenta.save()

                logger.info(f"Cuenta contable actualizada exitosamente: {cuenta.codigo}")

                # Retornar el objeto del modelo completo para serialización
                return cuenta

        except Exception as e:
            logger.error(f"Error actualizando cuenta: {e}")
            raise ValidationError(f"Error al actualizar cuenta: {str(e)}")
