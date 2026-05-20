"""
Use case: Anular Registro Presupuestal

Cambia el estado de un RP a ANULADO y libera diferencias
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal
from apps.autenticacion.models import Usuario


class AnularRPUseCase:
    """
    Use case para anular un RP

    Validaciones:
    - RP no debe estar ya anulado
    - No debe tener obligaciones asociadas
    - Se liberan las diferencias si existen
    """

    @staticmethod
    @transaction.atomic
    def ejecutar(rp_id: int, usuario: Usuario, motivo: str) -> RegistroPresupuestal:
        """
        Anular un RP

        Args:
            rp_id: ID del RP a anular
            usuario: Usuario que anula
            motivo: Motivo de la anulación

        Returns:
            RegistroPresupuestal: El RP anulado

        Raises:
            ValidationError: Si hay error en validaciones
        """

        try:
            rp = RegistroPresupuestal.objects.get(
                pk=rp_id,
                empresa=usuario.empresa
            )
        except RegistroPresupuestal.DoesNotExist:
            raise ValidationError('RP no encontrado')

        # Validar que no esté ya anulado
        if rp.estado == 'ANULADO':
            raise ValidationError('Este RP ya está anulado')

        # Validar motivo
        if not motivo or len(motivo) < 10:
            raise ValidationError('El motivo debe tener al menos 10 caracteres')

        # Validar que no tenga obligaciones
        if rp.tiene_obligaciones_asociadas:
            raise ValidationError(
                'No se puede anular un RP que tiene obligaciones presupuestales asociadas'
            )

        # Anular
        rp.anular(usuario, motivo)

        return rp
