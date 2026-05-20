"""Signals para generación automática de libros contables.

Estrategia: en `pre_save` recordamos el estado previo del comprobante;
en `post_save` detectamos la transición a CONTABILIZADO o ANULADO y
disparamos LibrosContablesService. Todo dentro de transaction.on_commit
para evitar disparar antes de que el cambio sea persistente.
"""

from __future__ import annotations

import logging

from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .events import (
    EVENT_COMPROBANTE_ANULADO,
    EVENT_COMPROBANTE_CONTABILIZADO,
    EVENT_COMPROBANTE_CREADO,
    EVENT_LIBRO_ACTUALIZADO,
)
from .event_emitter import emit
from .libros_service import LibrosContablesService, PeriodoCerradoError
from .models import ComprobanteContable, EstadoComprobante

logger = logging.getLogger(__name__)

_PREV_ESTADO_ATTR = "_prev_estado"


@receiver(pre_save, sender=ComprobanteContable)
def _snapshot_estado_previo(sender, instance: ComprobanteContable, **kwargs) -> None:
    if not instance.pk:
        setattr(instance, _PREV_ESTADO_ATTR, None)
        return
    try:
        previo = ComprobanteContable.objects.only("estado").get(pk=instance.pk)
        setattr(instance, _PREV_ESTADO_ATTR, previo.estado)
    except ComprobanteContable.DoesNotExist:
        setattr(instance, _PREV_ESTADO_ATTR, None)


@receiver(post_save, sender=ComprobanteContable)
def _disparar_libros_por_transicion(
    sender, instance: ComprobanteContable, created: bool, **kwargs
) -> None:
    if created:
        # Emisión inicial: comprobante creado (estado típicamente BORRADOR).
        emit(
            EVENT_COMPROBANTE_CREADO,
            tenant_id=instance.tenant_id,
            resource_id=instance.id,
            payload={
                "numero": instance.numero,
                "tipo_id": str(instance.tipo_id),
                "vigencia": instance.vigencia,
                "mes": instance.mes,
                "fecha": instance.fecha,
                "estado": instance.estado,
                "concepto": instance.concepto,
            },
        )
        return
    previo = getattr(instance, _PREV_ESTADO_ATTR, None)
    if previo == instance.estado:
        return

    if instance.estado == EstadoComprobante.CONTABILIZADO:
        accion = LibrosContablesService.procesar_comprobante
        evento = EVENT_COMPROBANTE_CONTABILIZADO
    elif instance.estado == EstadoComprobante.ANULADO and previo == EstadoComprobante.CONTABILIZADO:
        # Sólo revertimos si el comprobante había llegado a CONTABILIZADO
        accion = LibrosContablesService.procesar_anulacion
        evento = EVENT_COMPROBANTE_ANULADO
    else:
        return

    emit(
        evento,
        tenant_id=instance.tenant_id,
        resource_id=instance.id,
        payload={
            "numero": instance.numero,
            "vigencia": instance.vigencia,
            "mes": instance.mes,
            "fecha": instance.fecha,
            "estado": instance.estado,
            "estado_previo": previo,
        },
        dedupe_key=f"{evento}:{instance.tenant_id}:{instance.id}",
    )

    def _run() -> None:
        try:
            resultado = accion(instance)
        except PeriodoCerradoError:
            logger.warning(
                "Libros no actualizados: período cerrado (comprobante=%s)",
                instance.pk,
            )
            return
        except Exception:  # noqa: BLE001
            logger.exception(
                "Error generando libros para comprobante %s", instance.pk
            )
            return
        # Emisión libro actualizado — un evento por transición (NORMAL/REVERSO).
        emit(
            EVENT_LIBRO_ACTUALIZADO,
            tenant_id=instance.tenant_id,
            resource_id=instance.id,
            payload={
                "comprobante_id": str(instance.id),
                "vigencia": instance.vigencia,
                "mes": instance.mes,
                "tipo_movimiento": (
                    "REVERSO"
                    if instance.estado == EstadoComprobante.ANULADO
                    else "NORMAL"
                ),
                "resultado": resultado,
            },
            dedupe_key=(
                f"{EVENT_LIBRO_ACTUALIZADO}:{instance.tenant_id}:{instance.id}:"
                f"{'REVERSO' if instance.estado == EstadoComprobante.ANULADO else 'NORMAL'}"
            ),
        )

    transaction.on_commit(_run)
