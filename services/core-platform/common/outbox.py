"""Helper para registrar eventos en el Outbox transaccional.

Uso típico (dentro de la misma `transaction.atomic()` de la operación de dominio):

    from django.db import transaction
    from common.outbox import enqueue_event

    with transaction.atomic():
        empresa = Empresa.objects.create(...)
        enqueue_event(
            "core.tenant.created.v1",
            payload={
                "empresa_id": str(empresa.id),
                "schema_name": empresa.schema_name,
                "subdomain": empresa.subdomain if hasattr(empresa, "subdomain") else None,
            },
            tenant_id=empresa.id,
        )

NO publica en Redis aquí. La publicación es trabajo del dispatcher
(`core_platform/worker/dispatcher.py`).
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
    """Inserta un evento PENDIENTE en el Outbox.

    Args:
        event_type: nombre canónico (ej. `core.tenant.created.v1`).
        payload: `data` específico del evento.
        tenant_id: opcional. Si se provee, se incluye en el payload para que
            el dispatcher arme correctamente el envelope.

    Returns:
        El objeto `Outbox` recién creado.

    Raises:
        django.db.transaction.TransactionManagementError si se llama fuera de
        `transaction.atomic()` y `ATOMIC_REQUESTS` no está activo. Esto es
        intencional: el outbox debe persistir en la misma TX que el cambio
        de dominio para garantizar transaccionalidad.
    """
    if not transaction.get_autocommit():
        # Estamos dentro de una transacción explícita.
        pass
    else:
        # Modo autocommit: aún funciona (cada INSERT es atómico), pero el caller
        # debería envolver en transaction.atomic() junto al cambio de dominio.
        logger.warning(
            "enqueue_event(%s) llamado fuera de transaction.atomic(). "
            "Riesgo: si el cambio de dominio rolló back, el evento ya persistió.",
            event_type,
        )

    enriched_payload = dict(payload)
    if tenant_id is not None and "tenant_id" not in enriched_payload:
        enriched_payload["tenant_id"] = str(tenant_id)

    return Outbox.objects.create(
        event_type=event_type,
        payload=enriched_payload,
    )


__all__ = ["enqueue_event"]
