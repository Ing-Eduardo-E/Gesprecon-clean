"""Handlers de consumer cross-servicio — Fase C."""

from __future__ import annotations

import uuid

import pytest

from proc_consumer.handlers import get_handler
from proc_consumer.models import (
    CDPProjection, RPProjection, TenantCache, UserCache,
)

pytestmark = pytest.mark.django_db


def test_iam_tenant_updated_crea_cache():
    h = get_handler("iam.tenant.updated.v1")
    tid = uuid.uuid4()
    h({"data": {
        "tenant_id": str(tid),
        "schema_name": "demo",
        "nombre": "Demo SAS",
        "nit": "900000000-1",
    }})
    obj = TenantCache.objects.get(id=tid)
    assert obj.nombre == "Demo SAS"


def test_core_user_updated_crea_cache():
    h = get_handler("core.user.updated.v1")
    uid = uuid.uuid4()
    h({"data": {
        "user_id": str(uid),
        "email": "x@y.com",
        "tenant_id": str(uuid.uuid4()),
        "nombre_completo": "X Y",
        "is_active": True,
    }})
    assert UserCache.objects.get(id=uid).is_active is True


def test_core_user_deleted_desactiva():
    UserCache.objects.create(
        id=uuid.uuid4(), email="z@y.com", is_active=True,
    )
    uid = UserCache.objects.first().id
    get_handler("core.user.deleted.v1")({"data": {"user_id": str(uid)}})
    assert UserCache.objects.get(id=uid).is_active is False


def test_presupuesto_cdp_creado_crea_projection():
    cdp_id = uuid.uuid4()
    get_handler("presupuesto.cdp.creado.v1")({"data": {
        "cdp_id": str(cdp_id),
        "tenant_id": str(uuid.uuid4()),
        "valor": "1000000.00",
        "fecha": "2026-01-15",
    }})
    assert CDPProjection.objects.filter(id=cdp_id).exists()


def test_presupuesto_rp_creado_crea_projection():
    rp_id = uuid.uuid4()
    get_handler("presupuesto.rp.creado.v1")({"data": {
        "rp_id": str(rp_id),
        "tenant_id": str(uuid.uuid4()),
        "cdp_id": str(uuid.uuid4()),
        "valor": "500000.00",
        "fecha": "2026-02-01",
    }})
    assert RPProjection.objects.filter(id=rp_id).exists()


def test_get_handler_desconocido_es_none():
    assert get_handler("evento.inexistente.v1") is None


def test_handler_ignora_eventos_incompletos():
    """Sin tenant_id no debería crear TenantCache."""
    antes = TenantCache.objects.count()
    get_handler("iam.tenant.updated.v1")({"data": {"nombre": "x"}})
    assert TenantCache.objects.count() == antes
