"""Consumer genérico de Redis Streams para iam-service.

Patrón:
    XREAD BLOCK <ms> COUNT <n> STREAMS s1 s2 ... <last_id_s1> <last_id_s2> ...

Por cada entry devuelta:
    1. Parsear el payload (formato del dispatcher de core-platform:
       campos sueltos del envelope serializado).
    2. Resolver handler vía ``handlers.get_handler(event_type)``.
       Si no hay handler, el evento se ignora pero el checkpoint avanza.
    3. Avanzar ``last_id`` del checkpoint (transacción atómica con la
       ejecución del handler — si el handler levanta, no avanzamos).

Idempotencia: el checkpoint garantiza que un evento nunca se procesa
dos veces, asumiendo que XREAD no entrega el mismo id dos veces (cierto
para reads no-grupos). Para reintentos / DLQ se usaría XREADGROUP — fuera
del alcance B7.
"""

from __future__ import annotations

import json
import logging
import signal
import time
from dataclasses import dataclass, field
from typing import Any, Iterable

import redis
from django.conf import settings
from django.db import transaction

from .handlers import HANDLERS, EventHandler, get_handler
from .models import ConsumerCheckpoint

logger = logging.getLogger(__name__)

_START_FROM_BEGINNING = "0-0"


@dataclass
class ConsumerStats:
    cycles: int = 0
    delivered: int = 0
    handled: int = 0
    skipped_no_handler: int = 0
    failed: int = 0
    by_event_type: dict[str, int] = field(default_factory=dict)


class StreamConsumer:
    """Lee múltiples Redis Streams en un loop blocking, despacha a handlers."""

    def __init__(
        self,
        *,
        streams: Iterable[str] | None = None,
        redis_client: redis.Redis | None = None,
        redis_url: str | None = None,
        block_ms: int | None = None,
        batch_size: int | None = None,
    ):
        self.streams: list[str] = list(streams or settings.IAM_CONSUMER_STREAMS)
        if not self.streams:
            raise ValueError("StreamConsumer requiere al menos un stream.")
        self.block_ms = block_ms if block_ms is not None else settings.IAM_CONSUMER_BLOCK_MS
        self.batch_size = batch_size if batch_size is not None else settings.IAM_CONSUMER_BATCH
        self.redis_url = redis_url or settings.REDIS_URL
        self._client = redis_client
        self._shutdown = False
        self.stats = ConsumerStats()

    # ---- Lifecycle ----

    def _ensure_client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.Redis.from_url(self.redis_url, decode_responses=True)
        return self._client

    def shutdown(self) -> None:
        self._shutdown = True

    def _install_signal_handlers(self) -> None:
        def _handle(_signum, _frame):
            self.shutdown()
        try:
            signal.signal(signal.SIGINT, _handle)
            signal.signal(signal.SIGTERM, _handle)
        except (ValueError, AttributeError):
            # signal solo funciona en el hilo principal; en tests es opcional.
            pass

    # ---- Checkpoints ----

    def _load_checkpoints(self) -> dict[str, str]:
        existing = {
            cp.stream_name: cp.last_id
            for cp in ConsumerCheckpoint.objects.filter(stream_name__in=self.streams)
        }
        for s in self.streams:
            existing.setdefault(s, _START_FROM_BEGINNING)
        return existing

    @transaction.atomic
    def _persist_checkpoint(self, stream_name: str, last_id: str, *, processed: int = 0) -> None:
        cp, _ = ConsumerCheckpoint.objects.select_for_update().get_or_create(
            stream_name=stream_name,
            defaults={"last_id": _START_FROM_BEGINNING},
        )
        cp.last_id = last_id
        cp.events_processed = (cp.events_processed or 0) + processed
        cp.save(update_fields=["last_id", "events_processed", "updated_at"])

    # ---- Parsing ----

    @staticmethod
    def _parse_entry(fields: dict[str, str]) -> dict[str, Any]:
        """Deserializa los campos del XADD.

        El dispatcher persiste cada campo del envelope como par clave/valor en
        XADD. ``data`` es JSON-encoded (puede ser dict o string).
        """
        parsed: dict[str, Any] = dict(fields)
        if isinstance(parsed.get("data"), str):
            try:
                parsed["data"] = json.loads(parsed["data"])
            except json.JSONDecodeError:
                pass  # dejamos el string crudo
        return parsed

    # ---- Procesamiento ----

    def _process_entry(
        self,
        stream_name: str,
        entry_id: str,
        fields: dict[str, str],
    ) -> bool:
        """Despacha una entry. Devuelve True si se manejó (o se ignoró limpiamente)."""
        envelope = self._parse_entry(fields)
        event_type = envelope.get("event_type") or _event_type_from_stream(stream_name)
        handler: EventHandler | None = get_handler(event_type)

        self.stats.delivered += 1
        self.stats.by_event_type[event_type] = self.stats.by_event_type.get(event_type, 0) + 1

        if handler is None:
            logger.info("[iam_consumer] sin handler para %s (entry=%s); skip", event_type, entry_id)
            self.stats.skipped_no_handler += 1
            return True

        try:
            handler(envelope)
            self.stats.handled += 1
            return True
        except Exception as exc:  # noqa: BLE001 — handlers heterogéneos
            self.stats.failed += 1
            logger.exception(
                "[iam_consumer] handler %s falló en entry=%s: %s",
                event_type, entry_id, exc,
            )
            return False

    # ---- Loop ----

    def run_once(self) -> int:
        """Lee un único batch (no bloqueante si block=0). Devuelve N entries leídas."""
        checkpoints = self._load_checkpoints()
        client = self._ensure_client()
        streams_arg = {s: checkpoints[s] for s in self.streams}
        # block=None → modo no bloqueante; block=0 en Redis significa "bloquear infinito".
        block = self.block_ms if self.block_ms and self.block_ms > 0 else None
        response = client.xread(streams_arg, count=self.batch_size, block=block)
        if not response:
            return 0

        total = 0
        for stream_name, entries in response:
            advanced_to = checkpoints[stream_name]
            processed_in_stream = 0
            for entry_id, fields in entries:
                ok = self._process_entry(stream_name, entry_id, fields)
                if not ok:
                    # Detenemos el avance del checkpoint para este stream.
                    # F3.x sustituirá esto por DLQ + XREADGROUP.
                    break
                advanced_to = entry_id
                processed_in_stream += 1
                total += 1
            if advanced_to != checkpoints[stream_name]:
                self._persist_checkpoint(
                    stream_name, advanced_to, processed=processed_in_stream,
                )
        return total

    def run_forever(self) -> None:
        self._install_signal_handlers()
        logger.info(
            "iam_consumer arrancando: streams=%s block=%dms batch=%d redis=%s",
            self.streams, self.block_ms, self.batch_size, self.redis_url,
        )
        while not self._shutdown:
            try:
                self.run_once()
                self.stats.cycles += 1
            except redis.RedisError as exc:
                logger.warning("[iam_consumer] redis error: %s; retry en 1s", exc)
                time.sleep(1.0)
            except Exception:
                logger.exception("[iam_consumer] error inesperado")
                time.sleep(1.0)
        logger.info("iam_consumer detenido. stats=%s", self.stats)


def _event_type_from_stream(stream_name: str) -> str:
    """Convención: stream ``events.<event_type>`` → event_type = sufijo."""
    prefix = "events."
    return stream_name[len(prefix):] if stream_name.startswith(prefix) else stream_name
