"""Handlers de eventos `iam.tenant.*` para mantener la proyección local
``tenants.Empresa`` sincronizada con la fuente de verdad (iam-service).

Estrategia:
- `iam.tenant.created.v1`  → upsert por `id=tenant_id`. Si la fila ya existe,
  se actualizan los campos sincronizables (idempotencia).
- `iam.tenant.updated.v1`  → si trae `changed_fields`, sólo se aplican esos.
  Si no, se aplican todos los campos sincronizables (defensa-en-profundidad).
- `iam.tenant.deleted.v1`  → soft-delete local: `activa=False`. No borramos
  la fila (auditoría + integridad referencial con vigencias, etc.).

Campos sincronizados desde iam:
    Empresa.id          ← tenant_id
    Empresa.schema_name ← schema_name      (sólo en create — inmutable)
    Empresa.nombre      ← nombre
    Empresa.nit         ← nit

Campos NO sincronizados (responsabilidad local del operador): tipo,
subtipo, ubicación, contacto, licencia, configuración de días laborales.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Callable

from django.db import transaction

from tenants.models import Empresa, EmpresaDomain

logger = logging.getLogger(__name__)

EventHandler = Callable[[dict[str, Any]], None]


_SYNCABLE_FIELDS = {"nombre", "nit"}


def _coerce_uuid(value: Any) -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


def _placeholder_email(tenant_id: uuid.UUID) -> str:
    return f"tenant-{tenant_id}@iam.gesprecon.local"


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

@transaction.atomic
def handler_iam_tenant_created(event: dict[str, Any]) -> None:
    """Upsert de Empresa a partir de `iam.tenant.created.v1`."""
    data = event.get("data") or {}
    tenant_id = _coerce_uuid(data["tenant_id"])
    schema_name = data["schema_name"]
    nombre = data["nombre"]
    nit = data["nit"]
    domain_name = data.get("domain")

    defaults: dict[str, Any] = {
        "schema_name": schema_name,
        "nombre": nombre,
        "nit": nit,
        "email": _placeholder_email(tenant_id),
        "activa": True,
    }

    empresa, created = Empresa.objects.update_or_create(
        id=tenant_id, defaults=defaults,
    )

    if domain_name:
        EmpresaDomain.objects.update_or_create(
            tenant=empresa,
            defaults={"domain": domain_name, "is_primary": True},
        )

    logger.info(
        "[core_consumer] iam.tenant.created.v1 proyectado tenant_id=%s "
        "schema=%s created=%s",
        tenant_id, schema_name, created,
    )


@transaction.atomic
def handler_iam_tenant_updated(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    tenant_id = _coerce_uuid(data["tenant_id"])
    changed_fields = set(data.get("changed_fields") or _SYNCABLE_FIELDS)

    try:
        empresa = Empresa.objects.select_for_update().get(id=tenant_id)
    except Empresa.DoesNotExist:
        # Llegó el updated antes que el created (out-of-order); creamos la
        # proyección con los datos disponibles.
        logger.warning(
            "[core_consumer] iam.tenant.updated.v1 sin Empresa local; "
            "creando proyección defensiva tenant_id=%s", tenant_id,
        )
        handler_iam_tenant_created(event)
        return

    to_update: list[str] = []
    for field in _SYNCABLE_FIELDS & changed_fields:
        new_val = data.get(field)
        if new_val is not None and getattr(empresa, field) != new_val:
            setattr(empresa, field, new_val)
            to_update.append(field)

    if to_update:
        empresa.save(update_fields=to_update + ["updated_at"])
        logger.info(
            "[core_consumer] iam.tenant.updated.v1 aplicado tenant_id=%s fields=%s",
            tenant_id, to_update,
        )


@transaction.atomic
def handler_iam_tenant_deleted(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    tenant_id = _coerce_uuid(data["tenant_id"])

    updated = Empresa.objects.filter(id=tenant_id, activa=True).update(activa=False)
    if updated:
        logger.info("[core_consumer] iam.tenant.deleted.v1 → Empresa desactivada tenant_id=%s",
                    tenant_id)
    else:
        logger.info("[core_consumer] iam.tenant.deleted.v1 noop tenant_id=%s", tenant_id)


# ---------------------------------------------------------------------------
# Handlers core.user.* (F3.1) — proyección a UserRead
# ---------------------------------------------------------------------------

@transaction.atomic
def handler_core_user_updated(event: dict[str, Any]) -> None:
    """Upsert de UserRead a partir de `core.user.updated.v1`."""
    from django.utils import timezone

    from user_readmodel.models import UserRead

    data = event.get("data") or {}
    if "user_id" not in data or "email" not in data:
        logger.warning(
            "[core_consumer] core.user.updated.v1 payload incompleto event_id=%s",
            event.get("event_id"),
        )
        return

    user_id = _coerce_uuid(data["user_id"])
    tenant_id = _coerce_uuid(data["tenant_id"]) if data.get("tenant_id") else None

    defaults: dict[str, Any] = {
        "email": data["email"],
        "tenant_id": tenant_id,
        "last_sync_at": timezone.now(),
    }
    nombre_completo = data.get("nombre_completo") or ""
    if nombre_completo:
        defaults["nombre_completo"] = nombre_completo
    if "is_active" in data:
        defaults["is_active"] = bool(data["is_active"])

    _, created = UserRead.objects.update_or_create(id=user_id, defaults=defaults)
    logger.info(
        "[core_consumer] core.user.updated.v1 aplicado user_id=%s created=%s",
        user_id, created,
    )


@transaction.atomic
def handler_core_user_deleted(event: dict[str, Any]) -> None:
    """Baja lógica de UserRead a partir de `core.user.deleted.v1`."""
    from django.utils import timezone

    from user_readmodel.models import UserRead

    data = event.get("data") or {}
    if "user_id" not in data:
        logger.warning("[core_consumer] core.user.deleted.v1 payload incompleto")
        return

    user_id = _coerce_uuid(data["user_id"])
    updated = UserRead.objects.filter(id=user_id, is_active=True).update(
        is_active=False, last_sync_at=timezone.now(),
    )
    logger.info("[core_consumer] core.user.deleted.v1 user_id=%s updated=%s",
                user_id, updated)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

HANDLERS: dict[str, EventHandler] = {
    "iam.tenant.created.v1": handler_iam_tenant_created,
    "iam.tenant.updated.v1": handler_iam_tenant_updated,
    "iam.tenant.deleted.v1": handler_iam_tenant_deleted,
    "core.user.updated.v1": handler_core_user_updated,
    "core.user.deleted.v1": handler_core_user_deleted,
}


def get_handler(event_type: str) -> EventHandler | None:
    return HANDLERS.get(event_type)
