"""
F3.6.5 — Comportamiento del ``dedupe_key`` del outbox.

Tests sobre el emitter genérico y sobre ``build_dedupe_key``.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_dedupe_key -v 2 --keepdb
"""

from __future__ import annotations

from django.db import transaction
from django.test import TransactionTestCase

from apps.comun.models import OutboxEvent
from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event


class BuildDedupeKeyTests(TransactionTestCase):
    def test_es_deterministico(self):
        k1 = build_dedupe_key("topic.a.v1", 7, 42)
        k2 = build_dedupe_key("topic.a.v1", 7, 42)
        self.assertEqual(k1, k2)

    def test_cambia_con_inputs(self):
        k1 = build_dedupe_key("topic.a.v1", 7, 42)
        k2 = build_dedupe_key("topic.a.v1", 7, 99)
        self.assertNotEqual(k1, k2)

    def test_prefijo_legible(self):
        key = build_dedupe_key("topic.a.v1", 7, 42)
        self.assertTrue(key.startswith("topic.a.v1:7:42"))


class EmitterDedupeTests(TransactionTestCase):
    def setUp(self) -> None:
        OutboxEvent.objects.all().delete()

    def test_misma_dedupe_key_no_duplica(self):
        with transaction.atomic():
            emit_outbox_event(
                topic="test.evento.v1",
                payload={"x": 1},
                tenant_id=1,
                dedupe_key="fijo:1:1",
            )
        with transaction.atomic():
            emit_outbox_event(
                topic="test.evento.v1",
                payload={"x": 2},
                tenant_id=1,
                dedupe_key="fijo:1:1",
            )
        self.assertEqual(OutboxEvent.objects.filter(topic="test.evento.v1").count(), 1)
        # El primer payload sobrevive (segunda inserción es no-op)
        self.assertEqual(
            OutboxEvent.objects.get(topic="test.evento.v1").payload,
            {"x": 1},
        )

    def test_diferentes_keys_si_persisten(self):
        with transaction.atomic():
            emit_outbox_event(
                topic="test.evento.v1",
                payload={"i": 1},
                tenant_id=1,
                dedupe_key="k:1",
            )
            emit_outbox_event(
                topic="test.evento.v1",
                payload={"i": 2},
                tenant_id=1,
                dedupe_key="k:2",
            )
        self.assertEqual(OutboxEvent.objects.filter(topic="test.evento.v1").count(), 2)

    def test_rollback_no_persiste_evento(self):
        try:
            with transaction.atomic():
                emit_outbox_event(
                    topic="test.evento.v1",
                    payload={"x": 1},
                    tenant_id=1,
                    dedupe_key="rb:1",
                )
                raise RuntimeError("forzar rollback")
        except RuntimeError:
            pass
        self.assertEqual(
            OutboxEvent.objects.filter(dedupe_key="rb:1").count(),
            0,
        )
