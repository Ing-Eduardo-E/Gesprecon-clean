"""
Use case: Liberar Diferencias

Libera al presupuesto disponible las diferencias entre CDP y Contrato
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal
from apps.autenticacion.models import Usuario


class LiberarDiferenciasUseCase:
    """
    Use case para liberar diferencias de un RP

    Validaciones:
    - RP debe tener diferencias pendientes
    - Se distribuye proporcionalmente entre rubros
    """

    @staticmethod
    @transaction.atomic
    def ejecutar(rp_id: int, usuario: Usuario) -> RegistroPresupuestal:
        """
        Liberar diferencias

        Args:
            rp_id: ID del RP
            usuario: Usuario que libera

        Returns:
            RegistroPresupuestal: El RP con diferencias liberadas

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

        # Validar que haya diferencias
        if rp.valor_diferencia <= 0:
            raise ValidationError('No hay diferencias para liberar')

        # Liberar
        rp.liberar_diferencias(usuario)

        return rp
