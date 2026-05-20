"""Tests F3.5.j — Apertura de vigencia siguiente."""

from __future__ import annotations

import uuid

import pytest

from cont_core.cierre_service import CierreAnualError, CierreAnualService
from cont_core.models import (
    EstadoComprobante,
    Naturaleza,
    OrigenReferencia,
    ParametrizacionEntidad,
)
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


def _setup_balance(contab_client, tid):
    """Comprobante con DB activo 1 / CR pasivo 2 → saldos finales clase 1 y 2."""
    tipo = crear_tipo(tenant_id=tid, codigo="CC")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=6)
    activo = crear_cuenta(
        tenant_id=tid, codigo="110505", naturaleza=Naturaleza.DEBITO,
    )
    pasivo = crear_cuenta(
        tenant_id=tid, codigo="240101", naturaleza=Naturaleza.CREDITO,
    )
    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=activo.id, cuenta_cr_id=pasivo.id,
        vigencia=2025, mes=6, monto="2000.00",
    )
    r = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    cid = r.json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")
    return activo, pasivo


def test_apertura_genera_comprobante_balanceado(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _setup_balance(contab_client, tid)

    comp = CierreAnualService.apertura(tenant_id=tid, vigencia_siguiente=2026)
    assert comp.vigencia == 2026
    assert comp.mes == 1
    assert comp.origen_referencia == OrigenReferencia.APERTURA
    assert comp.origen_id == "apertura-2026"
    assert comp.estado == EstadoComprobante.CONTABILIZADO

    total_db = sum(a.debito for a in comp.asientos.all())
    total_cr = sum(a.credito for a in comp.asientos.all())
    assert total_db == total_cr
    assert total_db > 0


def test_apertura_idempotente(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _setup_balance(contab_client, tid)
    c1 = CierreAnualService.apertura(tenant_id=tid, vigencia_siguiente=2026)
    c2 = CierreAnualService.apertura(tenant_id=tid, vigencia_siguiente=2026)
    assert c1.id == c2.id


def test_apertura_sin_saldos_falla(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    with pytest.raises(CierreAnualError):
        CierreAnualService.apertura(tenant_id=tid, vigencia_siguiente=2026)


def test_endpoint_apertura(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _setup_balance(contab_client, tid)
    r = contab_client.post(
        "/api/contabilidad/apertura/",
        {"vigencia_siguiente": 2026}, format="json",
    )
    assert r.status_code == 201, r.content
    assert r.json()["origen_referencia"] == OrigenReferencia.APERTURA
