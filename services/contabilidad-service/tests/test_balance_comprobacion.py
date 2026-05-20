"""Tests del Balance de Comprobación (F3.5.d)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.eeff_service import BalanceComprobacionService
from cont_core.models import ConfiguracionContable, Naturaleza
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_basico(tenant_id):
    tipo = crear_tipo(tenant_id=tenant_id, codigo="CE")
    periodo = crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=1)
    activo = crear_cuenta(tenant_id=tenant_id, codigo="110505", nombre="Caja", naturaleza=Naturaleza.DEBITO)
    ingreso = crear_cuenta(tenant_id=tenant_id, codigo="413505", nombre="Servicios", naturaleza=Naturaleza.CREDITO)
    ConfiguracionContable.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        cuenta_caja=activo,
    )
    return {"tipo": tipo, "periodo": periodo, "activo": activo, "ingreso": ingreso}


def _registrar_y_contabilizar(client, tipo, periodo, db, cr, monto="500.00"):
    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=db.id, cuenta_cr_id=cr.id, monto=monto,
    )
    r = client.post("/api/contabilidad/comprobantes/", payload, format="json")
    assert r.status_code == 201, r.content
    cid = r.json()["id"]
    r2 = client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")
    assert r2.status_code == 200, r2.content
    return cid


def test_balance_comprobacion_calculo_basico(contab_client, setup_basico, tenant_id):
    _registrar_y_contabilizar(
        contab_client, setup_basico["tipo"], setup_basico["periodo"],
        setup_basico["activo"], setup_basico["ingreso"], monto="1000.00",
    )
    data = BalanceComprobacionService.generar(
        tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025, mes=1,
    )
    assert data["total_debitos"] == Decimal("1000.00")
    assert data["total_creditos"] == Decimal("1000.00")
    assert data["balanceado"] is True
    assert len(data["filas"]) == 2


def test_balance_comprobacion_endpoint(contab_client, setup_basico, tenant_id):
    _registrar_y_contabilizar(
        contab_client, setup_basico["tipo"], setup_basico["periodo"],
        setup_basico["activo"], setup_basico["ingreso"], monto="200.00",
    )
    resp = contab_client.get(
        "/api/contabilidad/balance-comprobacion/?vigencia=2025&mes=1"
    )
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["balanceado"] is True
    assert Decimal(str(body["total_debitos"])) == Decimal("200.00")


def test_balance_comprobacion_requiere_vigencia(contab_client):
    resp = contab_client.get("/api/contabilidad/balance-comprobacion/")
    assert resp.status_code == 400


def test_balance_comprobacion_aislado_por_tenant(
    contab_client, setup_basico, otro_tenant_client
):
    _registrar_y_contabilizar(
        contab_client, setup_basico["tipo"], setup_basico["periodo"],
        setup_basico["activo"], setup_basico["ingreso"], monto="300.00",
    )
    resp = otro_tenant_client.get(
        "/api/contabilidad/balance-comprobacion/?vigencia=2025&mes=1"
    )
    assert resp.status_code == 200
    assert resp.json()["filas"] == []
