"""Outbox dispatcher — publica eventos PENDIENTES en Redis Streams.

Loop:
    1. `SELECT ... FOR UPDATE SKIP LOCKED` los próximos N rows con
       `processed_at IS NULL`.
    2. Para cada row arma `EventEnvelope`, lo serializa y `XADD` al stream
       `events.<event_type>` con `MAXLEN ~10000`.
    3. Marca `processed_at = now()` si OK, o incrementa `attempts` + persiste
       `last_error` si falla.
    4. Sleep `idle_seconds` cuando no hay trabajo.

Tolerancia a fallos:
    - Reconecta a Redis con backoff exponencial (1s → 2s → 4s → 8s → 16s → 30s cap).
    - Trabaja con múltiples workers en paralelo gracias a `SKIP LOCKED`.
    - Graceful shutdown vía signal SIGINT/SIGTERM.

Ejecutar:
    python manage.py outbox_dispatcher
    python manage.py outbox_dispatcher --batch-size 50 --idle-seconds 2
"""

from __future__ import annotations

import logging
import signal
import time
import uuid
from dataclasses import dataclass
from typing import Iterable

import redis
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from common.event_envelope import EventEnvelope
from common.models import Outbox

logger = logging.getLogger(__name__)

_BACKOFF_SCHEDULE = (1, 2, 4, 8, 16, 30)
_DEFAULT_BATCH_SIZE = 100
_DEFAULT_IDLE_SECONDS = 1.0


@dataclass
class DispatcherStats:
    published: int = 0
    failed: int = 0
    cycles: int = 0


class OutboxDispatcher:
    def __init__(
        self,
        *,
        redis_url: str | None = None,
        batch_size: int = _DEFAULT_BATCH_SIZE,
        idle_seconds: float = _DEFAULT_IDLE_SECONDS,
        stream_maxlen: int | None = None,
    ):
        self.redis_url = redis_url or settings.REDIS_URL
        self.batch_size = batch_size
        self.idle_seconds = idle_seconds
        self.stream_maxlen = stream_maxlen if stream_maxlen is not None else getattr(
            settings, "OUTBOX_STREAM_MAXLEN", 10000
        )
        self._client: redis.Redis | None = None
        self._shutdown = False
        self.stats = DispatcherStats()

    # ---- lifecycle ----
    def run_forever(self) -> None:
        self._install_signal_handlers()
        logger.info("OutboxDispatcher arrancando: redis=%s batch=%d", self.redis_url, self.batch_size)
        while not self._shutdown:
            try:
                processed = self.run_once()
                self.stats.cycles += 1
                if processed == 0:
                    self._sleep(self.idle_seconds)
            except Exception as exc:  # noqa: BLE001
                logger.exception("Error en ciclo del dispatcher: %s", exc)
                self._sleep(min(30, 2 ** min(5, self.stats.cycles)))
        logger.info("OutboxDispatcher detenido. stats=%s", self.stats)

    def run_once(self) -> int:
        """Procesa un batch. Retorna número de eventos publicados (exitosos o fallidos)."""
        client = self._get_client()
        with transaction.atomic():
            batch: Iterable[Outbox] = (
                Outbox.objects
                .select_for_update(skip_locked=True)
                .filter(processed_at__isnull=True)
                .order_by("created_at")[: self.batch_size]
            )
            count = 0
            for row in batch:
                self._publish(client, row)
                count += 1
            return count

    def shutdown(self) -> None:
        self._shutdown = True

    # ---- internals ----
    def _publish(self, client: redis.Redis, row: Outbox) -> None:
        try:
            tenant_id_raw = row.payload.get("tenant_id") if isinstance(row.payload, dict) else None
            tenant_uuid: uuid.UUID | None = None
            if tenant_id_raw:
                try:
                    tenant_uuid = uuid.UUID(str(tenant_id_raw))
                except (ValueError, TypeError):
                    tenant_uuid = None

            envelope = EventEnvelope(
                event_type=row.event_type,
                payload=row.payload,
                tenant_id=tenant_uuid,
                event_id=row.id,
                occurred_at=row.created_at,
            )

            stream = f"events.{row.event_type}"
            client.xadd(
                stream,
                {"payload": envelope.to_json()},
                maxlen=self.stream_maxlen,
                approximate=True,
            )
            row.processed_at = timezone.now()
            row.attempts += 1
            row.last_error = ""
            row.save(update_fields=["processed_at", "attempts", "last_error"])
            self.stats.published += 1
            logger.info("Publicado %s id=%s → %s", row.event_type, row.id, stream)
        except Exception as exc:  # noqa: BLE001
            row.attempts += 1
            row.last_error = str(exc)[:1000]
            row.save(update_fields=["attempts", "last_error"])
            self.stats.failed += 1
            logger.error("Fallo publicando %s id=%s (attempt=%d): %s",
                         row.event_type, row.id, row.attempts, exc)

    def _get_client(self) -> redis.Redis:
        if self._client is not None:
            try:
                self._client.ping()
                return self._client
            except redis.RedisError:
                logger.warning("Conexión Redis caída, reconectando...")
                self._client = None
        last_err: Exception | None = None
        for attempt, delay in enumerate(_BACKOFF_SCHEDULE):
            try:
                self._client = redis.from_url(self.redis_url, decode_responses=False)
                self._client.ping()
                logger.info("Conectado a Redis: %s", self.redis_url)
                return self._client
            except redis.RedisError as exc:
                last_err = exc
                logger.warning("Conexión Redis intento %d falló: %s. Backoff %ds", attempt + 1, exc, delay)
                self._sleep(delay)
        raise RuntimeError(f"No se pudo conectar a Redis tras backoff: {last_err}")

    def _sleep(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while not self._shutdown and time.monotonic() < end:
            time.sleep(min(0.5, end - time.monotonic()))

    def _install_signal_handlers(self) -> None:
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                signal.signal(sig, lambda *_: self.shutdown())
            except ValueError:
                # Sólo se permite signal en main thread — ok ignorar para tests.
                pass


__all__ = ["OutboxDispatcher", "DispatcherStats"]
