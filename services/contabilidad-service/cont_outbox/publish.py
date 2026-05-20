from __future__ import annotations

import logging
import uuid
from typing import Any

from django.db import transaction

from .models import Outbox

logger = logging.getLogger(__name__)


def enqueue_event(event_type: str, payload: dict[str, Any], *,
                   tenant_id: uuid.UUID | None = None,
                   dedupe_key: str | None = None) -> Outbox:
    """Persiste un evento en el outbox.

    Si se pasa ``dedupe_key`` la operación es idempotente: dos llamadas con
    la misma ``dedupe_key`` devuelven el mismo row.
    """
    if transaction.get_autocommit():
        logger.warning("enqueue_event(%s) fuera de transaction.atomic()", event_type)
    enriched = dict(payload)
    if tenant_id is not None and "tenant_id" not in enriched:
        enriched["tenant_id"] = str(tenant_id)
    if dedupe_key is not None:
        obj, _ = Outbox.objects.get_or_create(
            dedupe_key=dedupe_key,
            defaults={"event_type": event_type, "payload": enriched},
        )
        return obj
    return Outbox.objects.create(event_type=event_type, payload=enriched)
