"""
F3.6.5 — Emitter del Outbox transaccional centralizado.

Uso recomendado:

    from apps.comun.services.outbox import emit_outbox_event

    emit_outbox_event(
        topic="beneficiarios.creado.v1",
        payload={"beneficiario_id": obj.pk, ...},
        tenant_id=tenant_id,
        dedupe_key="beneficiarios.creado.v1:5:1234",
    )

Garantías:
- La inserción real ocurre dentro de ``transaction.on_commit``: si la
  transacción que dispara la emisión hace rollback, el evento NO se
  persiste.
- ``dedupe_key`` es ``unique=True`` en BD → reintentos idempotentes.
- ``IntegrityError`` por duplicado se silencia (operación idempotente
  por diseño).

Helper público adicional:
    build_dedupe_key(*parts) → str    # hash estable + prefijo legible
    serialize_for_payload(value)     # convierte Decimals/dates/objetos
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from django.db import IntegrityError, transaction

logger = logging.getLogger(__name__)


def serialize_for_payload(value: Any) -> Any:
    """Convierte valores Python no-JSON nativos a primitivos serializables."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [serialize_for_payload(v) for v in value]
    if isinstance(value, dict):
        return {str(k): serialize_for_payload(v) for k, v in value.items()}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def build_dedupe_key(*parts: Any) -> str:
    """
    Construye una clave determinista combinando prefijo legible + hash.

    Ej: build_dedupe_key("beneficiarios.creado.v1", tenant_id, obj_id)
        → "beneficiarios.creado.v1:7:42:<sha256_8chars>"
    """
    cadena = "|".join(str(p) for p in parts)
    digest = hashlib.sha256(cadena.encode("utf-8")).hexdigest()[:16]
    prefijo = ":".join(str(p) for p in parts[:3])
    return f"{prefijo}:{digest}"


def _persistir(
    topic: str, payload: dict, *, tenant_id: int | None, dedupe_key: str,
) -> bool:
    """Inserción real. Devuelve True si insertó, False si ya existía."""
    # Import diferido para evitar ciclos en arranque de Django.
    from apps.comun.models.outbox import OutboxEvent

    try:
        OutboxEvent.objects.create(
            topic=topic,
            payload=payload,
            tenant_id=tenant_id,
            dedupe_key=dedupe_key,
        )
        return True
    except IntegrityError:
        logger.debug(
            "Outbox: dedupe_key=%r ya existe, omitiendo emisión.", dedupe_key,
        )
        return False
    except Exception:  # pragma: no cover — defensivo
        logger.exception("Outbox: falla persistiendo evento %s", topic)
        return False


def emit_outbox_event(
    topic: str,
    payload: dict,
    *,
    tenant_id: int | None = None,
    dedupe_key: str,
) -> None:
    """
    Agenda la emisión del evento. Se inserta cuando la transacción actual
    se confirma (``transaction.on_commit``).

    Si NO hay transacción abierta (modo autocommit), la inserción es
    inmediata (``on_commit`` la ejecuta sincrónicamente).
    """
    if not topic:
        raise ValueError("Outbox: 'topic' es obligatorio.")
    if not dedupe_key:
        raise ValueError("Outbox: 'dedupe_key' es obligatorio.")

    payload_serializable = serialize_for_payload(payload or {})

    def _hook() -> None:
        _persistir(
            topic, payload_serializable,
            tenant_id=tenant_id, dedupe_key=dedupe_key,
        )

    transaction.on_commit(_hook)


__all__ = [
    "build_dedupe_key",
    "emit_outbox_event",
    "serialize_for_payload",
]
