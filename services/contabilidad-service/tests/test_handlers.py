"""Handlers cross-servicio — iam/core."""

from __future__ import annotations

import uuid

import pytest

from cont_consumer.handlers import (
    handler_core_user_deleted,
    handler_core_user_updated,
    handler_iam_tenant_updated,
)
from cont_consumer.models import TenantCache, UserCache

pytestmark = pytest.mark.django_db


def test_handler_iam_tenant_updated_upsert():
    tid = uuid.uuid4()
    handler_iam_tenant_updated(
        {"data": {"tenant_id": str(tid), "nombre": "Alcaldía X", "nit": "900-1"}}
    )
    t = TenantCache.objects.get(id=tid)
    assert t.nombre == "Alcaldía X"
    assert t.nit == "900-1"


def test_handler_core_user_updated_upsert():
    uid = uuid.uuid4()
    tid = uuid.uuid4()
    handler_core_user_updated({
        "data": {
            "user_id": str(uid), "email": "a@b.co",
            "tenant_id": str(tid), "nombre_completo": "Ana",
            "is_active": True,
        }
    })
    u = UserCache.objects.get(id=uid)
    assert u.email == "a@b.co"
    assert u.tenant_id == tid
    assert u.is_active is True


def test_handler_core_user_deleted_marca_inactivo():
    uid = uuid.uuid4()
    UserCache.objects.create(id=uid, email="a@b.co", is_active=True)
    handler_core_user_deleted({"data": {"user_id": str(uid)}})
    assert UserCache.objects.get(id=uid).is_active is False


def test_handler_iam_tenant_ignora_payload_sin_tenant_id():
    handler_iam_tenant_updated({"data": {}})
    assert TenantCache.objects.count() == 0
