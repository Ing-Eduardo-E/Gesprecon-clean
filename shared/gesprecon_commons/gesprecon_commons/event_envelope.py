"""Sobre estándar de eventos para el event backbone Gesprecon.

Toda publicación al broker debe envolver el `data` específico en este sobre.
Formato pensado para schema registry (`shared/events/<evento>.schema.json`).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def _utcnow() -> datetime:
    return datetime.now(UTC)


class EventEnvelope(BaseModel):
    """Envelope canónico de evento Gesprecon.

    Campos:
        event_id:       UUIDv4 único del evento (idempotencia en consumers).
        event_type:     `<bounded-context>.<aggregate>.<verb>.<version>`.
                        Ej. `budget.cdp.certificado.v1`.
        occurred_at:    Timestamp ISO-8601 con zona horaria (UTC recomendado).
        tenant_id:      UUID del tenant. Obligatorio para todo evento de negocio.
        producer:       Nombre del servicio emisor (`core-platform`, `budget-service`, ...).
        trace_id:       OpenTelemetry trace id (opcional).
        schema_version: SemVer del schema del campo `data`.
        data:           Payload específico del evento (no validado aquí; cada evento
                        define su propio JSON Schema en `shared/events/`).
    """

    model_config = ConfigDict(extra="forbid")

    event_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    event_type: str
    occurred_at: datetime = Field(default_factory=_utcnow)
    tenant_id: uuid.UUID
    producer: str
    trace_id: str | None = None
    schema_version: str = "1.0.0"
    data: dict[str, Any]

    def to_broker_dict(self) -> dict[str, Any]:
        """Serialización para publicar en broker (UUID y datetime como strings)."""
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "occurred_at": self.occurred_at.isoformat(),
            "tenant_id": str(self.tenant_id),
            "producer": self.producer,
            "trace_id": self.trace_id,
            "schema_version": self.schema_version,
            "data": self.data,
        }


__all__ = ["EventEnvelope"]
