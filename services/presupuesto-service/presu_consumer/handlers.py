"""Handlers cross-servicio.

| event_type                  | efecto                                    |
|-----------------------------|-------------------------------------------|
| `iam.tenant.updated.v1`     | Upsert `TenantCache`.                     |
| `core.user.updated.v1`      | Upsert `UserCache`.                       |
| `core.user.deleted.v1`      | `UserCache.is_active=False`.              |
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Callable

from django.db import transaction
from django.utils import timezone

from .models import TenantCache, UserCache

logger = logging.getLogger(__name__)

EventHandler = Callable[[dict[str, Any]], None]


def _coerce_uuid(value: Any) -> uuid.UUID:
    if isinstance(value, uuid.UUID):
        return value
    return uuid.UUID(str(value))


@transaction.atomic
def handler_iam_tenant_updated(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "tenant_id" not in data:
        logger.warning("[presu_consumer] iam.tenant.updated.v1 sin tenant_id")
        return
    TenantCache.objects.update_or_create(
        id=_coerce_uuid(data["tenant_id"]),
        defaults={
            "schema_name": data.get("schema_name", "") or "",
            "nombre": data.get("nombre", "") or "",
            "nit": data.get("nit", "") or "",
            "domain": data.get("domain", "") or "",
            "last_sync_at": timezone.now(),
        },
    )


@transaction.atomic
def handler_core_user_updated(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "user_id" not in data or "email" not in data:
        logger.warning("[presu_consumer] core.user.updated.v1 payload incompleto")
        return
    tenant_id = _coerce_uuid(data["tenant_id"]) if data.get("tenant_id") else None
    defaults: dict[str, Any] = {
        "email": data["email"],
        "tenant_id": tenant_id,
        "last_sync_at": timezone.now(),
    }
    if "nombre_completo" in data:
        defaults["nombre_completo"] = data["nombre_completo"] or ""
    if "is_active" in data:
        defaults["is_active"] = bool(data["is_active"])
    UserCache.objects.update_or_create(id=_coerce_uuid(data["user_id"]), defaults=defaults)


@transaction.atomic
def handler_core_user_deleted(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "user_id" not in data:
        return
    UserCache.objects.filter(id=_coerce_uuid(data["user_id"])).update(
        is_active=False, last_sync_at=timezone.now(),
    )


HANDLERS: dict[str, EventHandler] = {
    "iam.tenant.updated.v1": handler_iam_tenant_updated,
    "core.user.updated.v1": handler_core_user_updated,
    "core.user.deleted.v1": handler_core_user_deleted,
}


def get_handler(event_type: str) -> EventHandler | None:
    return HANDLERS.get(event_type)
