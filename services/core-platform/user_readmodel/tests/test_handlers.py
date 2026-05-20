"""Tests F3.1 — handlers core.user.* proyectando a UserRead."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from core_consumer.handlers import (
    handler_core_user_deleted,
    handler_core_user_updated,
)
from user_readmodel.models import UserRead

pytestmark = pytest.mark.django_db


def _envelope(event_type: str, data: dict, tenant_id: str | None = None) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "occurred_at": "2026-05-17T10:00:00+00:00",
        "tenant_id": tenant_id or str(uuid.uuid4()),
        "producer": "core-platform",
        "schema_version": "1.0.0",
        "data": data,
    }


def test_proyectar_user_updated_crea_userread():
    user_id = uuid.uuid4()
    tenant_id = uuid.uuid4()
    handler_core_user_updated(_envelope(
        "core.user.updated.v1",
        {"user_id": str(user_id), "tenant_id": str(tenant_id),
         "email": "ana@empresa.local", "nombre_completo": "Ana López",
         "is_active": True},
    ))
    ur = UserRead.objects.get(id=user_id)
    assert ur.email == "ana@empresa.local"
    assert ur.nombre_completo == "Ana López"
    assert ur.tenant_id == tenant_id
    assert ur.is_active is True
    assert ur.last_sync_at is not None


def test_proyectar_user_updated_actualiza_si_existe():
    user_id = uuid.uuid4()
    UserRead.objects.create(id=user_id, email="x@y.local",
                            nombre_completo="Antes", is_active=True)
    handler_core_user_updated(_envelope(
        "core.user.updated.v1",
        {"user_id": str(user_id), "tenant_id": None,
         "email": "x@y.local", "nombre_completo": "Después",
         "is_active": True},
    ))
    ur = UserRead.objects.get(id=user_id)
    assert ur.nombre_completo == "Después"


def test_proyectar_user_updated_idempotente():
    user_id = uuid.uuid4()
    env = _envelope("core.user.updated.v1",
                    {"user_id": str(user_id), "tenant_id": None,
                     "email": "rep@y.local", "is_active": True})
    handler_core_user_updated(env)
    handler_core_user_updated(env)
    handler_core_user_updated(env)
    assert UserRead.objects.filter(id=user_id).count() == 1


def test_proyectar_user_deleted_marca_inactivo():
    ur = UserRead.objects.create(id=uuid.uuid4(), email="bye@y.local",
                                  is_active=True)
    handler_core_user_deleted(_envelope(
        "core.user.deleted.v1",
        {"user_id": str(ur.id), "tenant_id": str(uuid.uuid4()),
         "deleted_at": datetime.now(timezone.utc).isoformat()},
    ))
    ur.refresh_from_db()
    assert ur.is_active is False
    assert ur.last_sync_at is not None


def test_proyectar_user_deleted_noop_para_inexistente():
    handler_core_user_deleted(_envelope(
        "core.user.deleted.v1",
        {"user_id": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()),
         "deleted_at": "2026-05-17T10:00:00+00:00"},
    ))
    # Sin excepciones, sin filas afectadas.


def test_user_updated_payload_incompleto_no_falla():
    handler_core_user_updated(_envelope("core.user.updated.v1", {"tenant_id": str(uuid.uuid4())}))
    assert UserRead.objects.count() == 0
