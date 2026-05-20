"""Outbox transaccional — protocolo y helpers puros (sin Django).

Cada servicio Django define su modelo concreto heredando los campos descritos en el
docstring de `OutboxEventProtocol`. La función `build_event()` arma el `EventEnvelope`
correspondiente a partir de los datos de negocio antes de persistirlos en outbox.

Patrón:

    # En el servicio (Django):
    class CoreOutboxEvent(models.Model):
        id = models.UUIDField(primary_key=True, default=uuid.uuid4)
        event_type = models.CharField(max_length=128)
        tenant_id = models.UUIDField()
        payload = models.JSONField()
        occurred_at = models.DateTimeField(auto_now_add=True)
        status = models.CharField(
            max_length=20,
            choices=[(s, s) for s in OUTBOX_STATUSES],
            default=OUTBOX_PENDING,
        )
        published_at = models.DateTimeField(null=True)
        retry_count = models.IntegerField(default=0)
        last_error = models.TextField(null=True, blank=True)

        class Meta:
            indexes = [models.Index(fields=['status', 'occurred_at'])]

    # Al cambiar estado, dentro de transaction.atomic():
    envelope = build_event(
        event_type='core.tenant.provisioned.v1',
        tenant_id=empresa.id,
        producer='core-platform',
        data={'empresa_id': str(empresa.id), 'subdomain': empresa.subdomain},
    )
    CoreOutboxEvent.objects.create(
        id=envelope.event_id,
        event_type=envelope.event_type,
        tenant_id=envelope.tenant_id,
        payload=envelope.to_broker_dict(),
    )
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Final, Protocol, runtime_checkable

from .event_envelope import EventEnvelope

OUTBOX_PENDING: Final[str] = "PENDING"
OUTBOX_PUBLISHED: Final[str] = "PUBLISHED"
OUTBOX_FAILED: Final[str] = "FAILED"
OUTBOX_STATUSES: Final[tuple[str, ...]] = (OUTBOX_PENDING, OUTBOX_PUBLISHED, OUTBOX_FAILED)


@runtime_checkable
class OutboxEventProtocol(Protocol):
    """Forma esperada de un registro de outbox en cualquier servicio.

    Cada servicio define su propio modelo Django con estos campos.
    """

    id: uuid.UUID
    event_type: str
    tenant_id: uuid.UUID
    payload: dict[str, Any]
    occurred_at: datetime
    status: str
    published_at: datetime | None
    retry_count: int


def build_event(
    *,
    event_type: str,
    tenant_id: uuid.UUID,
    producer: str,
    data: dict[str, Any],
    schema_version: str = "1.0.0",
    trace_id: str | None = None,
) -> EventEnvelope:
    """Construye un `EventEnvelope` listo para persistir en outbox."""
    return EventEnvelope(
        event_type=event_type,
        tenant_id=tenant_id,
        producer=producer,
        data=data,
        schema_version=schema_version,
        trace_id=trace_id,
    )


__all__ = [
    "OUTBOX_PENDING",
    "OUTBOX_PUBLISHED",
    "OUTBOX_FAILED",
    "OUTBOX_STATUSES",
    "OutboxEventProtocol",
    "build_event",
]
