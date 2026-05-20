"""Tests del Outbox transaccional."""

from __future__ import annotations

import uuid

from django.db import transaction
from django.test import TestCase

from common.models import Outbox
from common.outbox import enqueue_event


class OutboxEnqueueTests(TestCase):
    def setUp(self):
        Outbox.objects.all().delete()

    def test_enqueue_event_persiste_en_outbox(self):
        with transaction.atomic():
            row = enqueue_event(
                "core.test.created.v1",
                payload={"foo": "bar"},
                tenant_id=uuid.UUID("00000000-0000-0000-0000-000000000001"),
            )
        self.assertIsNotNone(row.id)
        self.assertEqual(row.event_type, "core.test.created.v1")
        self.assertIsNone(row.processed_at)
        self.assertEqual(row.attempts, 0)
        self.assertEqual(row.payload["foo"], "bar")
        # tenant_id inyectado automáticamente
        self.assertEqual(
            row.payload["tenant_id"], "00000000-0000-0000-0000-000000000001"
        )

    def test_enqueue_event_sin_tenant_id_no_inyecta(self):
        with transaction.atomic():
            row = enqueue_event("core.test.event.v1", payload={"a": 1})
        self.assertNotIn("tenant_id", row.payload)

    def test_enqueue_event_respeta_tenant_id_en_payload(self):
        payload = {"tenant_id": "11111111-1111-1111-1111-111111111111"}
        with transaction.atomic():
            row = enqueue_event(
                "core.test.event.v1",
                payload=payload,
                tenant_id=uuid.UUID("22222222-2222-2222-2222-222222222222"),
            )
        # payload original gana cuando ya trae tenant_id
        self.assertEqual(
            row.payload["tenant_id"], "11111111-1111-1111-1111-111111111111"
        )


class OutboxRollbackTests(TestCase):
    """Verifica que un rollback de la TX (savepoint) elimina el evento del outbox."""

    def test_rollback_no_persiste_evento(self):
        Outbox.objects.all().delete()
        try:
            with transaction.atomic():
                enqueue_event("core.test.rollback.v1", payload={})
                raise RuntimeError("forzar rollback")
        except RuntimeError:
            pass
        self.assertEqual(
            Outbox.objects.filter(event_type="core.test.rollback.v1").count(), 0
        )
