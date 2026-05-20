"""
Use case: Expedir Registro Presupuestal

Cambia el estado de un RP de BORRADOR a EXPEDIDO
"""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal
from apps.autenticacion.models import Usuario


class ExpedirRPUseCase:
    """
    Use case para expedir un RP

    Validaciones:
    - RP debe estar en estado BORRADOR
    - RP debe tener al menos un CDP
    - Todos los CDPs deben estar CERTIFICADOS
    - Valor contrato <= suma CDPs
    """

    @staticmethod
    @transaction.atomic
    def ejecutar(rp_id: int, usuario: Usuario) -> RegistroPresupuestal:
        """
        Expedir un RP

        Args:
            rp_id: ID del RP a expedir
            usuario: Usuario que expide

        Returns:
            RegistroPresupuestal: El RP expedido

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

        # Validar que esté en BORRADOR
        if rp.estado != 'BORRADOR':
            raise ValidationError(
                f'Solo se puede expedir un RP en BORRADOR. Estado actual: {rp.estado}'
            )

        # Validar que tenga CDPs
        if not rp.cdps.exists():
            raise ValidationError('El RP debe tener al menos un CDP vinculado')

        # Validar que todos los CDPs estén certificados
        cdps_no_certificados = rp.cdps.exclude(cdp__estado='CERTIFICADO')
        if cdps_no_certificados.exists():
            raise ValidationError('Todos los CDPs deben estar en estado CERTIFICADO')

        # Validar que valor contrato no exceda suma de CDPs
        if rp.valor_contrato > rp.valor_cdp_total:
            raise ValidationError(
                f'Valor contrato (${rp.valor_contrato}) excede suma de CDPs (${rp.valor_cdp_total})'
            )

        # Expedir
        rp.expedir(usuario)

        return rp
