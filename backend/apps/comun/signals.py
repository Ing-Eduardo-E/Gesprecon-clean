"""
Signals para mantener consistencia de VigenciaFiscal

Estos signals aseguran que:
1. Solo exista UNA vigencia ABIERTA por empresa
2. empresa.vigencia_actual se mantenga actualizado
3. Las referencias se limpen al eliminar
"""
from django.db.models.signals import pre_save, post_save, post_delete
from django.dispatch import receiver
from django.core.exceptions import ValidationError
from apps.comun.models import VigenciaFiscal, Empresa, EstadoVigencia


@receiver(pre_save, sender=VigenciaFiscal)
def validar_una_vigencia_abierta(sender, instance, **kwargs):
    """
    Valida que solo exista UNA vigencia ABIERTA por empresa
    antes de guardar el modelo.

    Esta validación es complementaria a la validación en clean()
    y actúa como último resguardo.
    """
    if instance.estado == EstadoVigencia.ABIERTA:
        # Buscar si ya existe otra vigencia ABIERTA para esta empresa
        queryset = VigenciaFiscal.objects.filter(
            empresa=instance.empresa,
            estado=EstadoVigencia.ABIERTA
        )

        # Excluir la instancia actual si ya existe (update)
        if instance.pk:
            queryset = queryset.exclude(pk=instance.pk)

        if queryset.exists():
            raise ValidationError(
                'Ya existe una vigencia ABIERTA para esta empresa. '
                'Solo puede haber una vigencia activa por empresa.'
            )


@receiver(post_save, sender=VigenciaFiscal)
def actualizar_vigencia_actual_empresa(sender, instance, created, **kwargs):
    """
    Actualiza empresa.vigencia_actual cuando cambia el estado
    de una vigencia fiscal.

    - Si la vigencia pasa a ABIERTA, se convierte en la vigencia actual
    - Si la vigencia pasa de ABIERTA a otro estado, buscar nueva ABIERTA
    """
    # Solo actuar si el estado cambió a ABIERTA o desde ABIERTA
    try:
        # Obtener el estado anterior (si existía)
        if not created:
            from django.db.models import F
            old_instance = VigenciaFiscal.objects.filter(pk=instance.pk).first()
            if old_instance and old_instance.estado == instance.estado:
                # El estado no cambió, no hacer nada
                return

        empresa = instance.empresa
        if not empresa:
            return

        if instance.estado == EstadoVigencia.ABIERTA:
            # La vigencia se abrió, actualizar empresa.vigencia_actual
            empresa.vigencia_actual = instance
            empresa.save(update_fields=['vigencia_actual'])
        else:
            # La vigencia se cerró o pasó a FUTURA
            # Verificar si esta era la vigencia actual
            if empresa.vigencia_actual_id == instance.id:
                # Buscar otra vigencia ABIERTA o establecer None
                nueva_abierta = VigenciaFiscal.objects.filter(
                    empresa=empresa,
                    estado=EstadoVigencia.ABIERTA
                ).exclude(pk=instance.id).first()

                empresa.vigencia_actual = nueva_abierta
                empresa.save(update_fields=['vigencia_actual'])
    except Exception:
        # No fallar el save si hay un error al actualizar la empresa
        # Loggear el error en producción
        pass


@receiver(post_delete, sender=VigenciaFiscal)
def limpiar_vigencia_actual_empresa(sender, instance, **kwargs):
    """
    Limpia la referencia a vigencia actual cuando se elimina
    una vigencia que era la vigencia actual de la empresa.
    """
    try:
        empresa = instance.empresa
        if not empresa:
            return

        # Si la vigencia eliminada era la actual, limpiar la referencia
        if empresa.vigencia_actual_id == instance.id:
            # Buscar otra vigencia ABIERTA
            nueva_abierta = VigenciaFiscal.objects.filter(
                empresa=empresa,
                estado=EstadoVigencia.ABIERTA
            ).first()

            empresa.vigencia_actual = nueva_abierta
            empresa.save(update_fields=['vigencia_actual'])
    except Exception:
        # No fallar el delete si hay un error al actualizar la empresa
        pass
