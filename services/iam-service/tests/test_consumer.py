"""Tests B7 — StreamConsumer + checkpoints + handlers."""

from __future__ import annotations

import json
import uuid
from typing import Any

import fakeredis
import pytest

from iam_consumer import handlers as handlers_module
from iam_consumer.consumer import StreamConsumer
from iam_consumer.models import ConsumerCheckpoint

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _publish(client, stream: str, event_type: str, data: dict[str, Any]) -> str:
    """Imita el formato del dispatcher de core-platform."""
    envelope = {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "occurred_at": "2026-05-17T10:00:00+00:00",
        "tenant_id": str(uuid.uuid4()),
        "producer": "core-platform",
        "schema_version": "1.0.0",
        "data": json.dumps(data),
    }
    return client.xadd(stream, envelope)


@pytest.fixture
def fake_redis():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture(autouse=True)
def _capture_handlers(monkeypatch):
    """Reemplaza handlers reales por spies que cuentan llamadas."""
    calls: list[tuple[str, dict[str, Any]]] = []

    def make(name: str):
        def spy(event):
            calls.append((name, event))
        return spy

    monkeypatch.setitem(handlers_module.HANDLERS, "core.user.updated.v1", make("user.updated"))
    monkeypatch.setitem(handlers_module.HANDLERS, "core.user.deleted.v1", make("user.deleted"))
    monkeypatch.setitem(handlers_module.HANDLERS, "core.tenant.updated.v1", make("tenant.updated"))
    return calls


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_checkpoint_creado(fake_redis, _capture_handlers):
    _publish(fake_redis, "events.core.user.updated.v1", "core.user.updated.v1",
             {"user_id": "u1"})
    consumer = StreamConsumer(
        streams=["events.core.user.updated.v1"],
        redis_client=fake_redis,
        block_ms=0,
        batch_size=10,
    )
    n = consumer.run_once()
    assert n == 1
    cp = ConsumerCheckpoint.objects.get(stream_name="events.core.user.updated.v1")
    assert cp.last_id != "0-0"
    assert cp.events_processed == 1


def test_checkpoint_actualizado(fake_redis, _capture_handlers):
    stream = "events.core.user.updated.v1"
    _publish(fake_redis, stream, "core.user.updated.v1", {"user_id": "u1"})
    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    consumer.run_once()
    primer_id = ConsumerCheckpoint.objects.get(stream_name=stream).last_id

    _publish(fake_redis, stream, "core.user.updated.v1", {"user_id": "u2"})
    consumer.run_once()
    segundo_id = ConsumerCheckpoint.objects.get(stream_name=stream).last_id

    assert segundo_id > primer_id
    assert ConsumerCheckpoint.objects.get(stream_name=stream).events_processed == 2


def test_consumer_invoca_handler(fake_redis, _capture_handlers):
    _publish(fake_redis, "events.core.user.updated.v1",
             "core.user.updated.v1", {"user_id": "u-42"})
    _publish(fake_redis, "events.core.tenant.updated.v1",
             "core.tenant.updated.v1", {"nombre": "Acme"})
    consumer = StreamConsumer(
        streams=["events.core.user.updated.v1", "events.core.tenant.updated.v1"],
        redis_client=fake_redis, block_ms=0, batch_size=10,
    )
    consumer.run_once()
    names = [n for n, _ in _capture_handlers]
    assert "user.updated" in names
    assert "tenant.updated" in names


def test_consumer_idempotente(fake_redis, _capture_handlers):
    stream = "events.core.user.updated.v1"
    _publish(fake_redis, stream, "core.user.updated.v1", {"user_id": "u1"})
    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    consumer.run_once()
    assert len(_capture_handlers) == 1

    # Segunda corrida sin nuevos eventos: 0 entries leídas, handler no se invoca otra vez.
    n = consumer.run_once()
    assert n == 0
    assert len(_capture_handlers) == 1


def test_consumer_salta_eventos_anteriores(fake_redis, _capture_handlers):
    """Si ya hay un checkpoint, eventos previos al last_id no se reentregan."""
    stream = "events.core.user.updated.v1"
    _publish(fake_redis, stream, "core.user.updated.v1", {"user_id": "u-pre"})
    id_actual = list(fake_redis.xrange(stream))[0][0]

    # Preseed: marcamos el checkpoint como si ya hubiéramos procesado ese id.
    ConsumerCheckpoint.objects.create(stream_name=stream, last_id=id_actual)

    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    n = consumer.run_once()
    assert n == 0
    assert _capture_handlers == []

    # Un evento NUEVO sí debe entrar.
    _publish(fake_redis, stream, "core.user.updated.v1", {"user_id": "u-nuevo"})
    n2 = consumer.run_once()
    assert n2 == 1
    assert len(_capture_handlers) == 1


def test_evento_sin_handler_no_falla_y_avanza(fake_redis, _capture_handlers):
    """event_type sin handler: skip + checkpoint avanza igualmente."""
    stream = "events.core.unknown.v1"
    _publish(fake_redis, stream, "core.unknown.v1", {"x": 1})
    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    n = consumer.run_once()
    assert n == 1
    cp = ConsumerCheckpoint.objects.get(stream_name=stream)
    assert cp.last_id != "0-0"
    assert consumer.stats.skipped_no_handler == 1
    assert consumer.stats.handled == 0


def test_handler_que_falla_no_avanza_checkpoint(fake_redis, monkeypatch):
    """Si el handler levanta, el checkpoint NO avanza."""
    def boom(_event):
        raise RuntimeError("falla deliberada")

    monkeypatch.setitem(handlers_module.HANDLERS, "core.user.updated.v1", boom)

    stream = "events.core.user.updated.v1"
    _publish(fake_redis, stream, "core.user.updated.v1", {"user_id": "u1"})
    consumer = StreamConsumer(streams=[stream], redis_client=fake_redis,
                              block_ms=0, batch_size=10)
    consumer.run_once()
    assert not ConsumerCheckpoint.objects.filter(stream_name=stream).exists()
    assert consumer.stats.failed == 1


def test_run_once_sin_eventos_devuelve_cero(fake_redis, _capture_handlers):
    consumer = StreamConsumer(
        streams=["events.core.user.updated.v1"],
        redis_client=fake_redis, block_ms=0, batch_size=10,
    )
    assert consumer.run_once() == 0
