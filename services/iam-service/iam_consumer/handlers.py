"""Handlers de eventos cross-servicio (F3.0 — proyecciones reales).

Cada handler recibe el ``EventEnvelope`` deserializado (dict) y aplica la
proyección/regla correspondiente. La idempotencia se garantiza a dos niveles:

1. El consumer respeta el ``last_id`` del checkpoint (no relee).
2. El handler verifica el estado actual antes de mutar (UPSERT semántico).

Eventos manejados (F3.0):

| event_type                  | efecto en iam-service                              |
|-----------------------------|----------------------------------------------------|
| `core.user.updated.v1`      | Upsert en `users.User` (campos sincronizables).    |
| `core.user.deleted.v1`      | Marca `is_active=False` en `users.User`.           |
| `core.tenant.updated.v1`    | Sincroniza campos no-críticos de `Organization`.   |
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Callable

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

EventHandler = Callable[[dict[str, Any]], None]


def _coerce_uuid(value: Any) -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

@transaction.atomic
def handler_core_user_updated(event: dict[str, Any]) -> None:
    """Upsert de `User` desde un evento `core.user.updated.v1`.

    Proyección defensiva: iam-service es source-of-truth de usuarios, pero
    aceptamos updates de core mientras dure la migración del monolito.
    """
    from users.models import User  # noqa: PLC0415

    data = event.get("data") or {}
    if "user_id" not in data or "email" not in data:
        logger.warning(
            "[iam_consumer] core.user.updated.v1 ignorado por payload incompleto: %s",
            event.get("event_id"),
        )
        return

    user_id = _coerce_uuid(data["user_id"])
    tenant_id = _coerce_uuid(data["tenant_id"]) if data.get("tenant_id") else None

    defaults: dict[str, Any] = {
        "email": data["email"],
        "tenant_id": tenant_id,
    }
    if "nombre_completo" in data:
        defaults["nombre_completo"] = data["nombre_completo"]
    if "is_active" in data:
        defaults["is_active"] = bool(data["is_active"])

    user, created = User.objects.update_or_create(id=user_id, defaults=defaults)
    if created:
        # Usuarios traídos por proyección no tienen password local — se les
        # debe asignar uno por set-password antes de poder loguear.
        user.set_unusable_password()
        user.save(update_fields=["password"])

    logger.info(
        "[iam_consumer] core.user.updated.v1 aplicado user_id=%s created=%s",
        user_id, created,
    )


@transaction.atomic
def handler_core_user_deleted(event: dict[str, Any]) -> None:
    """Baja lógica de un `User` desde `core.user.deleted.v1`."""
    from users.models import User  # noqa: PLC0415

    data = event.get("data") or {}
    if "user_id" not in data:
        logger.warning("[iam_consumer] core.user.deleted.v1 ignorado por payload incompleto")
        return

    user_id = _coerce_uuid(data["user_id"])
    updated = User.objects.filter(id=user_id, is_active=True).update(is_active=False)
    if updated:
        logger.info("[iam_consumer] core.user.deleted.v1 → user desactivado %s", user_id)
    else:
        logger.info("[iam_consumer] core.user.deleted.v1 noop user_id=%s", user_id)


@transaction.atomic
def handler_core_tenant_updated(event: dict[str, Any]) -> None:
    """Sincroniza campos no-críticos de `Organization` desde core.

    iam-service es source-of-truth de organizations, pero core puede emitir
    actualizaciones a campos descriptivos (nombre humano, etc.) mientras
    queden módulos en el monolito que los gestionen.
    """
    from organizations.models import Organization  # noqa: PLC0415

    data = event.get("data") or {}
    if "tenant_id" not in data:
        logger.warning("[iam_consumer] core.tenant.updated.v1 ignorado por payload incompleto")
        return

    tenant_id = _coerce_uuid(data["tenant_id"])
    try:
        org = Organization.objects.select_for_update().get(id=tenant_id)
    except Organization.DoesNotExist:
        logger.warning(
            "[iam_consumer] core.tenant.updated.v1 sin Organization local; "
            "iam-service es source-of-truth, descartamos. tenant_id=%s",
            tenant_id,
        )
        return

    changed_fields = set(data.get("changed_fields") or ()) or {"nombre", "nit"}
    to_update: list[str] = []
    if "nombre" in changed_fields and data.get("nombre") and data["nombre"] != org.nombre:
        org.nombre = data["nombre"]
        to_update.append("nombre")
    if "nit" in changed_fields and data.get("nit") and data["nit"] != org.nit:
        org.nit = data["nit"]
        to_update.append("nit")

    if to_update:
        org.save(update_fields=to_update + ["updated_at"])
        logger.info(
            "[iam_consumer] core.tenant.updated.v1 aplicado tenant_id=%s fields=%s",
            tenant_id, to_update,
        )


# ---------------------------------------------------------------------------
# Registry: event_type → handler
# ---------------------------------------------------------------------------

HANDLERS: dict[str, EventHandler] = {
    "core.user.updated.v1": handler_core_user_updated,
    "core.user.deleted.v1": handler_core_user_deleted,
    "core.tenant.updated.v1": handler_core_tenant_updated,
}


def get_handler(event_type: str) -> EventHandler | None:
    return HANDLERS.get(event_type)
