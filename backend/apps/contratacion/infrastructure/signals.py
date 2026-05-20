"""
Signals del módulo de contratación.

Integración Contratación ↔ Presupuestal:
- Al aprobar una ADICIÓN contractual → se genera RP adicional automáticamente.
"""
import logging
from decimal import Decimal
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import transaction

logger = logging.getLogger(__name__)


TIPOS_ADICION = ('ADICION', 'ADICION_PRORROGA')
ESTADOS_APROBADA = ('APROBADA', 'APROBADO', 'VIGENTE')


@receiver(post_save, sender='contratacion.ModificacionContratoModel')
def crear_rp_adicional_al_aprobar(sender, instance, created, **kwargs):
    """
    Cuando una ModificacionContrato se marca como APROBADA con valor_adicion > 0,
    genera un RP adicional vinculado al contrato.

    Idempotente: no ejecuta si instance.rp_adicional ya existe.
    """
    if instance.tipo_modificacion not in TIPOS_ADICION:
        return
    if instance.estado not in ESTADOS_APROBADA:
        return
    if not instance.valor_adicion or Decimal(instance.valor_adicion) <= 0:
        return
    if instance.rp_adicional_id:
        return
    if not instance.cdp_adicional_id:
        logger.warning(
            f'Modificación {instance.id} aprobada sin cdp_adicional. '
            'No se puede generar RP adicional. Asigne CDP antes de aprobar.'
        )
        return

    contrato = instance.contrato
    rp_padre = contrato.registro_presupuestal
    if not rp_padre:
        logger.warning(
            f'Contrato {contrato.numero_contrato} sin registro_presupuestal. '
            'No se puede generar RP adicional.'
        )
        return

    from apps.presupuestal.application.use_cases.registros import CrearRPAdicionalUseCase

    def _ejecutar():
        try:
            rp_adicional = CrearRPAdicionalUseCase.ejecutar(
                rp_padre=rp_padre,
                cdp_adicional=instance.cdp_adicional,
                valor_adicion=Decimal(instance.valor_adicion),
                justificacion=instance.justificacion or '',
                usuario=instance.aprobado_por,
            )
            type(instance).objects.filter(pk=instance.pk).update(
                rp_adicional_id=rp_adicional.id
            )
            contrato_model = type(contrato)
            contrato_model.objects.filter(pk=contrato.pk).update(
                valor_adiciones=(contrato.valor_adiciones or Decimal('0')) + Decimal(instance.valor_adicion)
            )
            logger.info(
                f'RP adicional {rp_adicional.numero_rp} generado para '
                f'modificación {instance.id} del contrato {contrato.numero_contrato}'
            )
        except Exception as exc:
            logger.exception(
                f'Error generando RP adicional para modificación {instance.id}: {exc}'
            )
            raise

    transaction.on_commit(_ejecutar)
