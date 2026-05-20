"""Handlers cross-servicio para contabilidad-service."""

from __future__ import annotations

import logging
import uuid
from typing import Any, Callable

from django.db import transaction
from django.utils import timezone

from .models import TenantCache, UserCache

logger = logging.getLogger(__name__)

EventHandler = Callable[[dict[str, Any]], None]


def _safe_call_nomina(fn_name: str, event: dict[str, Any]) -> None:
    """Llama al servicio de nómina aislado de errores de payload.

    Import lazy para evitar dependencias cíclicas a la carga.
    """
    from cont_core.nomina_service import (
        NominaIntegracionService,
        PeriodoContableNoAbiertoError,
    )

    try:
        fn = getattr(NominaIntegracionService, fn_name)
        fn(event)
    except PeriodoContableNoAbiertoError as exc:
        logger.warning("[nomina] periodo no abierto: %s", exc)
    except KeyError as exc:
        logger.warning("[nomina] payload incompleto, falta %s", exc)
    except Exception:  # noqa: BLE001
        logger.exception("[nomina] error procesando %s", fn_name)


def _safe_call_presupuesto(fn_name: str, event: dict[str, Any]) -> None:
    """Llama al servicio de presupuesto aislado de errores de payload."""
    from cont_core.presupuesto_service import (
        PeriodoContableNoAbiertoError as PresNoAbierto,
        PresupuestoIntegracionService,
    )

    try:
        fn = getattr(PresupuestoIntegracionService, fn_name)
        fn(event)
    except PresNoAbierto as exc:
        logger.warning("[presupuesto] periodo no abierto: %s", exc)
    except KeyError as exc:
        logger.warning("[presupuesto] payload incompleto, falta %s", exc)
    except Exception:  # noqa: BLE001
        logger.exception("[presupuesto] error procesando %s", fn_name)


def _uuid(v: Any) -> uuid.UUID:
    return v if isinstance(v, uuid.UUID) else uuid.UUID(str(v))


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


def handler_nomina_periodo_aprobado(event: dict[str, Any]) -> None:
    _safe_call_nomina("procesar_periodo_nomina_aprobado", event)


def handler_nomina_pila_generada(event: dict[str, Any]) -> None:
    _safe_call_nomina("procesar_pila_generada", event)


def handler_presupuesto_op_causada(event: dict[str, Any]) -> None:
    _safe_call_presupuesto("procesar_op_causada", event)


def handler_presupuesto_pp_pagada(event: dict[str, Any]) -> None:
    _safe_call_presupuesto("procesar_pp_pagada", event)


def handler_presupuesto_ingreso_reconocido(event: dict[str, Any]) -> None:
    _safe_call_presupuesto("procesar_ingreso_reconocido", event)


def handler_presupuesto_ingreso_recaudado(event: dict[str, Any]) -> None:
    _safe_call_presupuesto("procesar_ingreso_recaudado", event)


HANDLERS: dict[str, EventHandler] = {
    "iam.tenant.updated.v1": handler_iam_tenant_updated,
    "core.user.updated.v1": handler_core_user_updated,
    "core.user.deleted.v1": handler_core_user_deleted,
    "nomina.periodo.aprobado.v1": handler_nomina_periodo_aprobado,
    "nomina.pila.generada.v1": handler_nomina_pila_generada,
    "presupuesto.op.causada.v1": handler_presupuesto_op_causada,
    "presupuesto.pp.pagada.v1": handler_presupuesto_pp_pagada,
    "presupuesto.ingreso.reconocido.v1": handler_presupuesto_ingreso_reconocido,
    "presupuesto.ingreso.recaudado.v1": handler_presupuesto_ingreso_recaudado,
}


def get_handler(event_type: str) -> EventHandler | None:
    return HANDLERS.get(event_type)
