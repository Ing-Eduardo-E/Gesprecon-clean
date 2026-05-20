from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import fakeredis
import pytest

from presu_consumer.consumer import StreamConsumer
from presu_consumer.handlers import (
    handler_core_user_deleted,
    handler_core_user_updated,
    handler_iam_tenant_updated,
)
from presu_consumer.models import ConsumerCheckpoint, TenantCache, UserCache

pytestmark = pytest.mark.django_db


def _env(event_type, data, tenant_id=None):
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "occurred_at": "2026-05-17T10:00:00+00:00",
        "tenant_id": tenant_id or str(uuid.uuid4()),
        "producer": "iam-service",
        "schema_version": "1.0.0",
        "data": data,
    }


def test_handler_iam_tenant_updated_upserta_cache():
    tid = uuid.uuid4()
    handler_iam_tenant_updated(_env(
        "iam.tenant.updated.v1",
        {"tenant_id": str(tid), "schema_name": "demo",
         "nombre": "Demo", "nit": "900000000-1", "domain": "demo.local"},
    ))
    cache = TenantCache.objects.get(id=tid)
    assert cache.schema_name == "demo"
    assert cache.nombre == "Demo"


def test_handler_core_user_updated_upserta_user():
    uid = uuid.uuid4()
    handler_core_user_updated(_env(
        "core.user.updated.v1",
        {"user_id": str(uid), "tenant_id": str(uuid.uuid4()),
         "email": "x@y.local", "nombre_completo": "X"},
    ))
    assert UserCache.objects.get(id=uid).email == "x@y.local"


def test_handler_core_user_deleted_marca_inactivo():
    uc = UserCache.objects.create(id=uuid.uuid4(), email="b@y.local", is_active=True)
    handler_core_user_deleted(_env(
        "core.user.deleted.v1",
        {"user_id": str(uc.id), "tenant_id": str(uuid.uuid4()),
         "deleted_at": datetime.now(timezone.utc).isoformat()},
    ))
    uc.refresh_from_db()
    assert uc.is_active is False


def _publish(client, stream, event_type, data):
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


def test_consumer_invoca_handler_y_avanza_checkpoint():
    redis = fakeredis.FakeRedis(decode_responses=True)
    stream = "events.iam.tenant.updated.v1"
    tid = uuid.uuid4()
    _publish(redis, stream, "iam.tenant.updated.v1",
              {"tenant_id": str(tid), "schema_name": "demo",
               "nombre": "Demo", "nit": "900-1", "domain": "d.local"})
    consumer = StreamConsumer(streams=[stream], redis_client=redis,
                                block_ms=0, batch_size=10)
    n = consumer.run_once()
    assert n == 1
    cp = ConsumerCheckpoint.objects.get(stream_name=stream)
    assert cp.last_id != "0-0"
    assert TenantCache.objects.filter(id=tid).exists()
