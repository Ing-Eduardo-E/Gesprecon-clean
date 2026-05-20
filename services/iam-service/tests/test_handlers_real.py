"""Tests F3.0 — handlers reales de proyección (core.user.* / core.tenant.updated.*)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from iam_consumer.handlers import (
    handler_core_tenant_updated,
    handler_core_user_deleted,
    handler_core_user_updated,
)
from organizations.models import Organization
from users.models import User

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


# ---------------------------------------------------------------------------
# core.user.updated.v1 — upsert
# ---------------------------------------------------------------------------

def test_core_user_updated_crea_usuario_si_no_existe():
    user_id = uuid.uuid4()
    tenant_id = uuid.uuid4()
    handler_core_user_updated(_envelope(
        "core.user.updated.v1",
        {"user_id": str(user_id), "tenant_id": str(tenant_id),
         "email": "remoto@gesprecon.local", "nombre_completo": "Remoto Pruebas",
         "is_active": True},
    ))
    u = User.objects.get(id=user_id)
    assert u.email == "remoto@gesprecon.local"
    assert u.nombre_completo == "Remoto Pruebas"
    assert u.tenant_id == tenant_id
    # Sin password local hasta set-password.
    assert not u.has_usable_password()


def test_core_user_updated_actualiza_si_existe(db):
    existing = User.objects.create_user(
        email="local@gesprecon.local", password="P4ssw0rd-Local-2026!",
        nombre_completo="Antes",
    )
    handler_core_user_updated(_envelope(
        "core.user.updated.v1",
        {"user_id": str(existing.id), "tenant_id": None,
         "email": "local@gesprecon.local", "nombre_completo": "Después",
         "is_active": True},
    ))
    existing.refresh_from_db()
    assert existing.nombre_completo == "Después"
    # Password local preservado (no se sobrescribe en updates).
    assert existing.check_password("P4ssw0rd-Local-2026!")


def test_core_user_updated_payload_incompleto_no_falla():
    handler_core_user_updated(_envelope("core.user.updated.v1", {"tenant_id": str(uuid.uuid4())}))
    assert User.objects.count() == 0


# ---------------------------------------------------------------------------
# core.user.deleted.v1 — soft delete
# ---------------------------------------------------------------------------

def test_core_user_deleted_desactiva_usuario():
    u = User.objects.create_user(email="vamos@gesprecon.local",
                                  password="P4ssw0rd-Larga-2026!")
    assert u.is_active is True

    handler_core_user_deleted(_envelope(
        "core.user.deleted.v1",
        {"user_id": str(u.id), "tenant_id": str(uuid.uuid4()),
         "deleted_at": datetime.now(timezone.utc).isoformat()},
    ))
    u.refresh_from_db()
    assert u.is_active is False


def test_core_user_deleted_noop_para_usuario_inexistente():
    handler_core_user_deleted(_envelope(
        "core.user.deleted.v1",
        {"user_id": str(uuid.uuid4()), "tenant_id": str(uuid.uuid4()),
         "deleted_at": "2026-05-17T10:00:00+00:00"},
    ))
    # No exception, no rows changed.


# ---------------------------------------------------------------------------
# core.tenant.updated.v1 — sync limitado
# ---------------------------------------------------------------------------

def test_core_tenant_updated_sincroniza_campos_descriptivos():
    org = Organization.objects.create(
        nombre="Alcaldía X", nit="900000001-1",
        schema_name="alcaldia_x", domain="x.gesprecon.local",
    )
    handler_core_tenant_updated(_envelope(
        "core.tenant.updated.v1",
        {"tenant_id": str(org.id), "nombre": "Alcaldía X v2",
         "nit": "900000001-1", "changed_fields": ["nombre"]},
    ))
    org.refresh_from_db()
    assert org.nombre == "Alcaldía X v2"


def test_core_tenant_updated_sin_organization_local_es_noop():
    handler_core_tenant_updated(_envelope(
        "core.tenant.updated.v1",
        {"tenant_id": str(uuid.uuid4()), "nombre": "Fantasma",
         "nit": "900000002-1", "changed_fields": ["nombre"]},
    ))
    # No exception, no rows changed.
