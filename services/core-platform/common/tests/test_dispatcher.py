"""Tests del OutboxDispatcher con Redis fake."""

from __future__ import annotations

import uuid

import fakeredis
from django.db import transaction
from django.test import TestCase

from common.models import Outbox
from common.outbox import enqueue_event
from core_platform.worker.dispatcher import OutboxDispatcher


def _make_dispatcher(client=None) -> OutboxDispatcher:
    d = OutboxDispatcher(batch_size=10, idle_seconds=0.0, stream_maxlen=1000)
    d._client = client or fakeredis.FakeRedis(decode_responses=False)
    return d


class OutboxDispatcherTests(TestCase):
    def setUp(self):
        Outbox.objects.all().delete()
        self.redis = fakeredis.FakeRedis(decode_responses=False)
        self.dispatcher = _make_dispatcher(self.redis)

    def _enqueue(self, n: int = 1, event_type: str = "core.test.event.v1"):
        with transaction.atomic():
            for i in range(n):
                enqueue_event(event_type, payload={"i": i, "tenant_id": str(uuid.uuid4())})

    def test_run_once_publica_y_marca_processed(self):
        self._enqueue(3)
        published = self.dispatcher.run_once()
        self.assertEqual(published, 3)
        self.assertEqual(self.dispatcher.stats.published, 3)
        self.assertEqual(self.dispatcher.stats.failed, 0)
        # marcadas processed
        self.assertEqual(
            Outbox.objects.filter(processed_at__isnull=True).count(), 0
        )
        # Redis recibió XADD en stream namespaced
        self.assertEqual(self.redis.xlen("events.core.test.event.v1"), 3)

    def test_run_once_idempotente_segundo_run_no_publica(self):
        self._enqueue(2)
        self.dispatcher.run_once()
        published_again = self.dispatcher.run_once()
        self.assertEqual(published_again, 0)
        self.assertEqual(self.redis.xlen("events.core.test.event.v1"), 2)

    def test_run_once_sin_pendientes_retorna_cero(self):
        self.assertEqual(self.dispatcher.run_once(), 0)
        self.assertEqual(self.dispatcher.stats.published, 0)

    def test_fallo_publicacion_incrementa_attempts_y_last_error(self):
        self._enqueue(1)

        class BoomClient:
            def ping(self):
                return True

            def xadd(self, *a, **kw):
                raise RuntimeError("boom redis")

        self.dispatcher._client = BoomClient()
        self.dispatcher.run_once()
        row = Outbox.objects.first()
        self.assertIsNotNone(row)
        self.assertIsNone(row.processed_at)
        self.assertEqual(row.attempts, 1)
        self.assertIn("boom redis", row.last_error)
        self.assertEqual(self.dispatcher.stats.failed, 1)

    def test_respeta_batch_size(self):
        self._enqueue(5)
        d = _make_dispatcher(self.redis)
        d.batch_size = 2
        self.assertEqual(d.run_once(), 2)
        self.assertEqual(d.run_once(), 2)
        self.assertEqual(d.run_once(), 1)
        self.assertEqual(d.run_once(), 0)
