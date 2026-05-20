"""Helper centralizado para emisión de eventos al outbox.

Se asegura de:
- Normalizar payload (UUID/Decimal/date/datetime → str/float).
- Inyectar ``timestamp`` ISO8601 y ``tenant_id``.
- Garantizar idempotencia mediante ``dedupe_key``.
- Enviar dentro de la misma transacción (patrón outbox).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from django.db import transaction

from cont_outbox.publish import enqueue_event


def _normaliza(valor: Any) -> Any:
    if isinstance(valor, Decimal):
        return f"{valor:.2f}"
    if isinstance(valor, uuid.UUID):
        return str(valor)
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {str(k): _normaliza(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_normaliza(v) for v in valor]
    return valor


def emit(
    event_type: str,
    *,
    tenant_id: uuid.UUID | str,
    resource_id: uuid.UUID | str | None = None,
    payload: dict[str, Any] | None = None,
    dedupe_key: str | None = None,
):
    """Emite un evento al outbox de forma idempotente.

    Si ``dedupe_key`` es ``None`` se construye como
    ``"{event_type}:{tenant_id}:{resource_id}"`` cuando hay ``resource_id``.
    Si no hay ``resource_id`` el evento no es idempotente (cada emisión
    crea un row nuevo).
    """
    base: dict[str, Any] = {
        "tenant_id": str(tenant_id),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if resource_id is not None:
        base["resource_id"] = str(resource_id)
    if payload:
        base.update(_normaliza(payload))

    key = dedupe_key
    if key is None and resource_id is not None:
        key = f"{event_type}:{tenant_id}:{resource_id}"

    # Si el caller no está en transaction.atomic(), `enqueue_event` emite un
    # warning pero igual persiste. Lo envolvemos defensivamente.
    if transaction.get_autocommit():
        with transaction.atomic():
            return enqueue_event(event_type, base, tenant_id=tenant_id, dedupe_key=key)
    return enqueue_event(event_type, base, tenant_id=tenant_id, dedupe_key=key)
