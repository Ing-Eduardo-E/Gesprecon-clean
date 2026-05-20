"""Signals de configuracion — invalidación de caché de responsables y dual-write E2."""
import logging

from django.core.cache import cache
from django.db.models.signals import post_delete, post_save, pre_delete
from django.dispatch import receiver

logger = logging.getLogger(__name__)


def _invalidar_cache_empresa(empresa_id: int) -> None:
    """Invalida todas las entradas cacheadas de firmantes de una empresa.

    Estrategia: incrementamos un contador de versión por empresa. La clave de
    cache de `firmantes_service.obtener_firmantes` incluye la versión, por lo
    que tras incrementar, todas las entradas viejas quedan inalcanzables.
    """
    if not empresa_id:
        return
    key = f'responsables:empresa:{empresa_id}:version'
    try:
        cache.incr(key)
    except ValueError:
        # La clave no existe aún; la inicializamos.
        cache.set(key, 1, None)


@receiver(post_save, sender='configuracion.ResponsableSistema')
def _on_responsable_save(sender, instance, **kwargs):
    _invalidar_cache_empresa(instance.empresa_id)


@receiver(post_delete, sender='configuracion.ResponsableSistema')
def _on_responsable_delete(sender, instance, **kwargs):
    _invalidar_cache_empresa(instance.empresa_id)


@receiver(post_save, sender='configuracion.ResponsableRolDocumento')
def _on_rol_save(sender, instance, **kwargs):
    if instance.responsable_id:
        _invalidar_cache_empresa(instance.responsable.empresa_id)


@receiver(post_delete, sender='configuracion.ResponsableRolDocumento')
def _on_rol_delete(sender, instance, **kwargs):
    if instance.responsable_id:
        _invalidar_cache_empresa(instance.responsable.empresa_id)


# ---------------------------------------------------------------------------
# Etapa E2 — Doble escritura: ResponsableDocumento (viejo) → ResponsableSistema
# ---------------------------------------------------------------------------
# Se conectan con string sender ('app_label.ModelName') para evitar import
# circular durante el arranque y para tolerar la ausencia futura del modelo viejo.

@receiver(post_save, sender='presupuestal.ResponsableDocumento')
def _on_legacy_responsable_save(sender, instance, **kwargs):
    """Refleja cambios del modelo viejo en el modelo nuevo."""
    try:
        from apps.configuracion.sync_responsables import sync_from_responsable_documento
        sync_from_responsable_documento(instance)
    except Exception as exc:  # pragma: no cover — defensa
        # En E2 no debemos bloquear escrituras al modelo viejo si la sync falla.
        logger.exception(
            'Dual-write sync falló para ResponsableDocumento#%s: %s',
            getattr(instance, 'pk', None), exc,
        )


@receiver(pre_delete, sender='presupuestal.ResponsableDocumento')
def _on_legacy_responsable_delete(sender, instance, **kwargs):
    """Desactiva el ResponsableSistema correspondiente cuando el viejo se elimina.

    Usamos pre_delete porque el FK `legacy_responsable_documento` declarado en
    `ResponsableSistema` tiene on_delete=SET_NULL: en post_delete ya estaría
    puesto a NULL y no podríamos identificar el registro a desactivar.
    """
    try:
        from apps.configuracion.sync_responsables import sync_delete_responsable_documento
        sync_delete_responsable_documento(instance)
    except Exception as exc:  # pragma: no cover
        logger.exception(
            'Dual-write delete falló para ResponsableDocumento#%s: %s',
            getattr(instance, 'pk', None), exc,
        )
