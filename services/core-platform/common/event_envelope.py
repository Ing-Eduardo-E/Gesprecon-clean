"""EventEnvelope local de core-platform.

Re-usa `gesprecon_commons.EventEnvelope` (sobre canónico cross-servicio) y añade
una factory que inyecta `producer="core-platform"` automáticamente.

El sobre publicado en Redis Streams tiene los campos definidos en §7.4 del Plan
Maestro:
    {
      "event_id":       "uuid-v4",
      "event_type":     "<bounded-context>.<aggregate>.<verb>.<version>",
      "occurred_at":    "ISO-8601 con TZ",
      "tenant_id":      "uuid",          # opcional para eventos cross-tenant
      "producer":       "core-platform",
      "trace_id":       "otel-trace-id", # opcional
      "schema_version": "1.0.0",
      "data":           { ... payload específico ... }
    }
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from gesprecon_commons import EventEnvelope as _CommonsEnvelope

PRODUCER_NAME = "core-platform"


class EventEnvelope:
    """Wrapper liviano sobre `gesprecon_commons.EventEnvelope`.

    API estable independiente de la lib externa. Permite método `to_json()`
    y atributos directos sin exponer detalles internos de pydantic.
    """

    __slots__ = ("_inner",)

    def __init__(
        self,
        event_type: str,
        payload: dict[str, Any],
        *,
        producer: str = PRODUCER_NAME,
        tenant_id: uuid.UUID | None = None,
        trace_id: str | None = None,
        schema_version: str = "1.0.0",
        event_id: uuid.UUID | None = None,
        occurred_at: datetime | None = None,
    ):
        # `gesprecon_commons.EventEnvelope.tenant_id` es UUID obligatorio;
        # para eventos cross-tenant inyectamos un UUID zero.
        tid = tenant_id if tenant_id is not None else uuid.UUID(int=0)
        self._inner = _CommonsEnvelope(
            event_id=event_id or uuid.uuid4(),
            event_type=event_type,
            occurred_at=occurred_at or datetime.now(timezone.utc),
            tenant_id=tid,
            producer=producer,
            trace_id=trace_id,
            schema_version=schema_version,
            data=payload,
        )

    # ---- propiedades directas ----
    @property
    def id(self) -> uuid.UUID:
        return self._inner.event_id

    @property
    def event_type(self) -> str:
        return self._inner.event_type

    @property
    def occurred_at(self) -> datetime:
        return self._inner.occurred_at

    @property
    def producer(self) -> str:
        return self._inner.producer

    @property
    def tenant_id(self) -> uuid.UUID:
        return self._inner.tenant_id

    @property
    def schema(self) -> str:
        return self._inner.schema_version

    @property
    def payload(self) -> dict[str, Any]:
        return self._inner.data

    # ---- serialización ----
    def to_dict(self) -> dict[str, Any]:
        return self._inner.to_broker_dict()

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":"))


__all__ = ["EventEnvelope", "PRODUCER_NAME"]
