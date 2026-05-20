"""Tests F3.0 del StreamConsumer (sin tocar Empresa real)."""

from __future__ import annotations

import json
import uuid
from typing import Any

import fakeredis
import pytest

from core_consumer import handlers as handlers_module
from core_consumer.consumer import StreamConsumer
from core_consumer.models import ConsumerCheckpoint

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _publish(client, stream: str, event_type: str, data: dict[str, Any]) -> str:
    envelope = {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "occurred_at": "2026-05-17T10:00:00+00:00",
        "tenant_id": str(uuid.uuid4()),
        "producer": "iam-service",
        "schema_version": "1.0.0",
        "data": json.dumps(data),
    }
    return client.xadd(stream, envelope)


@pytest.fixture
def fake_redis():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture
def capture_handlers(monkeypatch):
    """Reemplaza handlers reales por spies que evitan tocar la DB."""
    calls: list[tuple[str, dict[str, Any]]] = []

    def make(name: str):
        def spy(event):
            calls.append((name, event))
        return spy

    monkeypatch.setitem(handlers_module.HANDLERS, "iam.tenant.created.v1", make("created"))
    monkeypatch.setitem(handlers_module.HANDLERS, "iam.tenant.updated.v1", make("updated"))
    monkeypatch.setitem(handlers_module.HANDLERS, "iam.tenant.deleted.v1", make("deleted"))
    return calls


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_consumer_proyectar_tenant_created_invoca_handler(fake_redis, capture_handlers):
    _publish(fake_redis, "events.iam.tenant.created.v1",
             "iam.tenant.created.v1",
             {"tenant_id": str(uuid.uuid4()), "schema_name": "demo",
              "domain": "demo.gesprecon.local", "nombre": "Demo", "nit": "900000000-1"})
    consumer = StreamConsumer(
        streams=["events.iam.tenant.created.v1"],
        redis_client=fake_redis, block_ms=0, batch_size=10,
    )
    n = consumer.run_once()
    assert n == 1
    nombres = [n for n, _ in capture_handlers]
    assert "created" in nombres


def test_consumer_proyectar_tenant_updated_y_deleted(fake_redis, capture_handlers):
    streams = [
        "events.iam.tenant.created.v1",
        "events.iam.tenant.updated.v1",
        "events.iam.tenant.deleted.v1",
    ]
    tid = str(uuid.uuid4())
    _publish(fake_redis, streams[0], "iam.tenant.created.v1",
             {"tenant_id": tid, "schema_name": "demo",
              "domain": "demo.gesprecon.local", "nombre": "Demo", "nit": "900000000-1"})
    _publish(fake_redis, streams[1], "iam.tenant.updated.v1",
             {"tenant_id": tid, "schema_name": "demo",
              "domain": "demo.gesprecon.local", "nombre": "Demo S.A.",
              "nit": "900000000-1", "changed_fields": ["nombre"]})
    _publish(fake_redis, streams[2], "iam.tenant.deleted.v1",
             {"tenant_id": tid, "schema_name": "demo",
              "deleted_at": "2026-05-17T10:00:00+00:00"})

    consumer = StreamConsumer(streams=streams, redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    consumer.run_once()
    nombres = [n for n, _ in capture_handlers]
    assert nombres == ["created", "updated", "deleted"]


def test_checkpoint_persiste_por_stream(fake_redis, capture_handlers):
    stream = "events.iam.tenant.created.v1"
    _publish(fake_redis, stream, "iam.tenant.created.v1",
             {"tenant_id": str(uuid.uuid4()), "schema_name": "x",
              "domain": "x.local", "nombre": "X", "nit": "900000000-1"})
    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    consumer.run_once()
    cp = ConsumerCheckpoint.objects.get(stream_name=stream)
    assert cp.last_id != "0-0"
    assert cp.events_processed == 1


def test_consumer_idempotente(fake_redis, capture_handlers):
    stream = "events.iam.tenant.created.v1"
    _publish(fake_redis, stream, "iam.tenant.created.v1",
             {"tenant_id": str(uuid.uuid4()), "schema_name": "y",
              "domain": "y.local", "nombre": "Y", "nit": "900000000-1"})
    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    consumer.run_once()
    n = consumer.run_once()
    assert n == 0
    assert len(capture_handlers) == 1


def test_handler_que_falla_no_avanza_checkpoint(fake_redis, monkeypatch):
    def boom(_e):
        raise RuntimeError("falla deliberada")

    monkeypatch.setitem(handlers_module.HANDLERS, "iam.tenant.created.v1", boom)

    stream = "events.iam.tenant.created.v1"
    _publish(fake_redis, stream, "iam.tenant.created.v1",
             {"tenant_id": str(uuid.uuid4()), "schema_name": "z",
              "domain": "z.local", "nombre": "Z", "nit": "900000000-1"})
    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    consumer.run_once()
    assert not ConsumerCheckpoint.objects.filter(stream_name=stream).exists()
    assert consumer.stats.failed == 1
