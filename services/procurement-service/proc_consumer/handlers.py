"""Handlers cross-servicio para procurement-service."""

from __future__ import annotations

import logging
import uuid
from datetime import date
from decimal import Decimal
from typing import Any, Callable

from django.db import transaction
from django.utils import timezone

from .models import (
    CDPProjection, RPProjection, TenantCache, UserCache,
)

logger = logging.getLogger(__name__)

EventHandler = Callable[[dict[str, Any]], None]


def _uuid(v: Any) -> uuid.UUID:
    return v if isinstance(v, uuid.UUID) else uuid.UUID(str(v))


def _date(v: Any) -> date:
    return v if isinstance(v, date) else date.fromisoformat(str(v))


@transaction.atomic
def handler_iam_tenant_updated(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "tenant_id" not in data:
        return
    TenantCache.objects.update_or_create(
        id=_uuid(data["tenant_id"]),
        defaults={
            "schema_name": data.get("schema_name", "") or "",
            "nombre": data.get("nombre", "") or "",
            "nit": data.get("nit", "") or "",
            "last_sync_at": timezone.now(),
        },
    )


@transaction.atomic
def handler_core_user_updated(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "user_id" not in data or "email" not in data:
        return
    tenant_id = _uuid(data["tenant_id"]) if data.get("tenant_id") else None
    UserCache.objects.update_or_create(
        id=_uuid(data["user_id"]),
        defaults={
            "email": data["email"],
            "tenant_id": tenant_id,
            "nombre_completo": data.get("nombre_completo", "") or "",
            "is_active": bool(data.get("is_active", True)),
            "last_sync_at": timezone.now(),
        },
    )


@transaction.atomic
def handler_core_user_deleted(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "user_id" not in data:
        return
    UserCache.objects.filter(id=_uuid(data["user_id"])).update(
        is_active=False, last_sync_at=timezone.now(),
    )


@transaction.atomic
def handler_presupuesto_cdp_creado(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "cdp_id" not in data:
        return
    CDPProjection.objects.update_or_create(
        id=_uuid(data["cdp_id"]),
        defaults={
            "tenant_id": _uuid(data["tenant_id"]),
            "gasto_id": _uuid(data["gasto_id"]) if data.get("gasto_id") else None,
            "valor": Decimal(str(data["valor"])),
            "fecha": _date(data["fecha"]),
            "last_sync_at": timezone.now(),
        },
    )


@transaction.atomic
def handler_presupuesto_rp_creado(event: dict[str, Any]) -> None:
    data = event.get("data") or {}
    if "rp_id" not in data:
        return
    RPProjection.objects.update_or_create(
        id=_uuid(data["rp_id"]),
        defaults={
            "tenant_id": _uuid(data["tenant_id"]),
            "cdp_id": _uuid(data["cdp_id"]) if data.get("cdp_id") else None,
            "valor": Decimal(str(data["valor"])),
            "fecha": _date(data["fecha"]),
            "last_sync_at": timezone.now(),
        },
    )


HANDLERS: dict[str, EventHandler] = {
    "iam.tenant.updated.v1": handler_iam_tenant_updated,
    "core.user.updated.v1": handler_core_user_updated,
    "core.user.deleted.v1": handler_core_user_deleted,
    "presupuesto.cdp.creado.v1": handler_presupuesto_cdp_creado,
    "presupuesto.rp.creado.v1": handler_presupuesto_rp_creado,
}


def get_handler(event_type: str) -> EventHandler | None:
    return HANDLERS.get(event_type)
