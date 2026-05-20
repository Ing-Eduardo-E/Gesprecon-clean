"""Outbox: enqueue persiste evento y enriquece tenant_id."""

from __future__ import annotations

import uuid

import pytest
from django.db import transaction

from cont_outbox.models import Outbox
from cont_outbox.publish import enqueue_event

pytestmark = pytest.mark.django_db


def test_enqueue_persiste_outbox_row():
    with transaction.atomic():
        ev = enqueue_event("contabilidad.test.v1", {"foo": "bar"})
    assert Outbox.objects.filter(id=ev.id).exists()
    assert ev.event_type == "contabilidad.test.v1"
    assert ev.payload["foo"] == "bar"
    assert ev.processed_at is None
    assert ev.attempts == 0


def test_enqueue_inyecta_tenant_id_en_payload():
    tid = uuid.uuid4()
    with transaction.atomic():
        ev = enqueue_event("contabilidad.test.v1", {"foo": "bar"}, tenant_id=tid)
    assert ev.payload["tenant_id"] == str(tid)


def test_enqueue_respeta_tenant_id_explicito_en_payload():
    tid_a = uuid.uuid4()
    tid_b = uuid.uuid4()
    with transaction.atomic():
        ev = enqueue_event(
            "contabilidad.test.v1",
            {"tenant_id": str(tid_b), "foo": "bar"},
            tenant_id=tid_a,
        )
    # El payload explícito gana, el kwarg solo rellena si falta.
    assert ev.payload["tenant_id"] == str(tid_b)
