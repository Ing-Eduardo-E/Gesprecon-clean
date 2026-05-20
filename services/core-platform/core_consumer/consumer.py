"""Consumer genérico de Redis Streams — core-platform.

Lee streams `events.iam.tenant.*` (y cualquier otro configurado en
``CORE_CONSUMER_STREAMS``) y aplica los handlers correspondientes a la
proyección local. Mismo contrato que `iam_consumer.consumer.StreamConsumer`
en iam-service — código duplicado intencionalmente para no introducir un
binding fuerte entre servicios.

Idempotencia: ``ConsumerCheckpoint`` recuerda el último id procesado por
stream. Si el handler levanta, el cursor no avanza para ese stream.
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

from .handlers import EventHandler, get_handler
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
    def __init__(
        self,
        *,
        streams: Iterable[str] | None = None,
        redis_client: redis.Redis | None = None,
        redis_url: str | None = None,
        block_ms: int | None = None,
        batch_size: int | None = None,
    ):
        self.streams: list[str] = list(streams or settings.CORE_CONSUMER_STREAMS)
        if not self.streams:
            raise ValueError("StreamConsumer requiere al menos un stream.")
        self.block_ms = block_ms if block_ms is not None else settings.CORE_CONSUMER_BLOCK_MS
        self.batch_size = batch_size if batch_size is not None else settings.CORE_CONSUMER_BATCH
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
        parsed: dict[str, Any] = dict(fields)
        if isinstance(parsed.get("data"), str):
            try:
                parsed["data"] = json.loads(parsed["data"])
            except json.JSONDecodeError:
                pass
        return parsed

    # ---- Procesamiento ----

    def _process_entry(
        self,
        stream_name: str,
        entry_id: str,
        fields: dict[str, str],
    ) -> bool:
        envelope = self._parse_entry(fields)
        event_type = envelope.get("event_type") or _event_type_from_stream(stream_name)
        handler: EventHandler | None = get_handler(event_type)

        self.stats.delivered += 1
        self.stats.by_event_type[event_type] = self.stats.by_event_type.get(event_type, 0) + 1

        if handler is None:
            logger.info("[core_consumer] sin handler para %s (entry=%s); skip", event_type, entry_id)
            self.stats.skipped_no_handler += 1
            return True

        try:
            handler(envelope)
            self.stats.handled += 1
            return True
        except Exception as exc:  # noqa: BLE001
            self.stats.failed += 1
            logger.exception(
                "[core_consumer] handler %s falló en entry=%s: %s",
                event_type, entry_id, exc,
            )
            return False

    # ---- Loop ----

    def run_once(self) -> int:
        checkpoints = self._load_checkpoints()
        client = self._ensure_client()
        streams_arg = {s: checkpoints[s] for s in self.streams}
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
                    break
                advanced_to = entry_id
                processed_in_stream += 1
                total += 1
            if advanced_to != checkpoints[stream_name]:
                self._persist_checkpoint(stream_name, advanced_to,
                                         processed=processed_in_stream)
        return total

    def run_forever(self) -> None:
        self._install_signal_handlers()
        logger.info(
            "core_consumer arrancando: streams=%s block=%dms batch=%d redis=%s",
            self.streams, self.block_ms, self.batch_size, self.redis_url,
        )
        while not self._shutdown:
            try:
                self.run_once()
                self.stats.cycles += 1
            except redis.RedisError as exc:
                logger.warning("[core_consumer] redis error: %s; retry en 1s", exc)
                time.sleep(1.0)
            except Exception:
                logger.exception("[core_consumer] error inesperado")
                time.sleep(1.0)
        logger.info("core_consumer detenido. stats=%s", self.stats)


def _event_type_from_stream(stream_name: str) -> str:
    prefix = "events."
    return stream_name[len(prefix):] if stream_name.startswith(prefix) else stream_name
