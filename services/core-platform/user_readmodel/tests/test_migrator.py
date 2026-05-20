"""Tests F3.2 — migrate_tenants_from_monolith."""

from __future__ import annotations

import uuid

import pytest

from common.models import Outbox
from core_platform.testing import ensure_public_tenant
from tenants.models import Empresa, EmpresaDomain
from user_readmodel.migrator import migrate

pytestmark = pytest.mark.django_db


def _row(**overrides) -> dict:
    suffix = uuid.uuid4().hex[:8]
    digits = "".join(c for c in suffix if c.isdigit()).ljust(9, "0")[:9]
    base = {
        "id": str(uuid.uuid4()),
        "schema_name": f"acme_{suffix}",
        "domain": f"acme-{suffix}.gesprecon.local",
        "nombre": f"ACME {suffix}",
        "nit": f"{digits}-1",
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# Migrador básico
# ---------------------------------------------------------------------------

def test_migrador_crea_tenants_faltantes(db):
    rows = [_row(), _row(), _row()]
    report = migrate(rows, apply=True)
    assert report.created == 3
    assert report.skipped_existing == 0
    assert report.invalid == 0
    assert Empresa.objects.filter(id__in=[r["id"] for r in rows]).count() == 3
    # Cada uno con su EmpresaDomain primario.
    for r in rows:
        assert EmpresaDomain.objects.filter(domain=r["domain"], is_primary=True).exists()


def test_migrador_no_duplica(db):
    row = _row()
    migrate([row], apply=True)
    report2 = migrate([row], apply=True)
    assert report2.created == 0
    assert report2.skipped_existing == 1
    assert Empresa.objects.filter(id=row["id"]).count() == 1


def test_migrador_idempotente_emite_eventos_solo_una_vez(db):
    row = _row()
    eventos_iniciales = Outbox.objects.filter(event_type="iam.tenant.created.v1").count()
    migrate([row], apply=True)
    migrate([row], apply=True)
    migrate([row], apply=True)
    eventos_finales = Outbox.objects.filter(event_type="iam.tenant.created.v1").count()
    assert eventos_finales - eventos_iniciales == 1


def test_migrador_actualiza_dominios(db):
    """Si la Empresa ya existe (proyectada desde iam), no se pisa, pero el
    dominio puede provenir del row legacy: no creamos otro EmpresaDomain.
    """
    pub = ensure_public_tenant()
    row = _row(id=str(pub.id), schema_name=pub.schema_name, domain="public.localhost")
    report = migrate([row], apply=True)
    # Empresa preexistente → skipped.
    assert report.skipped_existing == 1
    # Domain `public.localhost` ya creado por ensure_public_tenant().
    assert EmpresaDomain.objects.filter(domain="public.localhost").count() == 1


def test_migrador_emite_evento_iam_tenant_created(db):
    row = _row()
    antes = Outbox.objects.filter(event_type="iam.tenant.created.v1").count()
    migrate([row], apply=True)
    eventos = Outbox.objects.filter(event_type="iam.tenant.created.v1").order_by("-created_at")
    assert eventos.count() == antes + 1
    payload = eventos.first().payload
    assert payload["tenant_id"] == row["id"]
    assert payload["schema_name"] == row["schema_name"]
    assert payload["nombre"] == row["nombre"]
    assert payload["nit"] == row["nit"]


def test_migrador_dry_run_no_persiste(db):
    row = _row()
    report = migrate([row], apply=False)
    assert report.dry_run is True
    assert report.created == 1   # contó la intención
    # Pero nada quedó en DB:
    assert not Empresa.objects.filter(id=row["id"]).exists()


def test_migrador_rechaza_payload_invalido(db):
    rows = [
        _row(id="no-es-uuid"),       # id inválido
        _row(nit=""),                # nit vacío → falta
        _row(),                      # ok
    ]
    report = migrate(rows, apply=True)
    assert report.invalid == 2
    assert report.created == 1


def test_migrador_no_pisa_empresa_proyectada_desde_iam(db):
    pub = ensure_public_tenant()
    rows = [_row(id=str(pub.id), schema_name=pub.schema_name,
                  nombre="OTRO_NOMBRE", nit="999999999-9")]
    migrate(rows, apply=True)
    pub.refresh_from_db()
    # Su nombre original se mantiene — no se pisa.
    assert pub.nombre == "Public"
