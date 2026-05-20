"""Helper para encolar eventos en el outbox.

Llamar SIEMPRE dentro de la misma ``transaction.atomic()`` del cambio de
dominio. Si la transacción rolla back, el evento no queda persistido.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from django.db import transaction

from .models import Outbox

logger = logging.getLogger(__name__)


def enqueue_event(
    event_type: str,
    payload: dict[str, Any],
    *,
    tenant_id: uuid.UUID | None = None,
) -> Outbox:
    """Inserta un evento PENDIENTE en el outbox de iam-service."""
    if transaction.get_autocommit():
        logger.warning(
            "enqueue_event(%s) llamado fuera de transaction.atomic(). "
            "Riesgo: si el cambio de dominio rolla back, el evento ya persistió.",
            event_type,
        )

    enriched = dict(payload)
    if tenant_id is not None and "tenant_id" not in enriched:
        enriched["tenant_id"] = str(tenant_id)

    return Outbox.objects.create(event_type=event_type, payload=enriched)
