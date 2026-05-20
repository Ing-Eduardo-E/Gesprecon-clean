"""Tests del Estado de Cambios en el Patrimonio Neto (F3.5.d)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.eeff_service import ECPNService
from cont_core.models import MarcoNormativo, Naturaleza, ParametrizacionEntidad
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_patrimonio(tenant_id):
    tipo = crear_tipo(tenant_id=tenant_id, codigo="CC")
    periodo = crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=1)
    capital = crear_cuenta(
        tenant_id=tenant_id, codigo="310505", nombre="Capital fiscal",
        naturaleza=Naturaleza.CREDITO,
    )
    activo = crear_cuenta(
        tenant_id=tenant_id, codigo="110505", nombre="Caja",
        naturaleza=Naturaleza.DEBITO,
    )
    return {"tipo": tipo, "periodo": periodo, "capital": capital, "activo": activo}


def test_ecpn_marco_normativo_gobierno_por_default(contab_client, tenant_id):
    data = ECPNService.generar(
        tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025,
    )
    assert data["marco_normativo"] == MarcoNormativo.GOBIERNO


def test_ecpn_marco_normativo_eice(contab_client, tenant_id):
    ParametrizacionEntidad.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        razon_social="EICE Demo",
        nit="900111222",
        marco_normativo=MarcoNormativo.EICE,
    )
    data = ECPNService.generar(
        tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025,
    )
    assert data["marco_normativo"] == MarcoNormativo.EICE


def test_ecpn_calcula_incrementos_patrimonio(contab_client, setup_patrimonio, tenant_id):
    payload = payload_comprobante_balanceado(
        tipo_id=setup_patrimonio["tipo"].id,
        periodo_id=setup_patrimonio["periodo"].id,
        cuenta_db_id=setup_patrimonio["activo"].id,
        cuenta_cr_id=setup_patrimonio["capital"].id,
        monto="5000.00",
    )
    r = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    cid = r.json()["id"]
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    data = ECPNService.generar(
        tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025,
    )
    capital_codigo = setup_patrimonio["capital"].codigo
    fila = next(f for f in data["actual"] if f["codigo"] == capital_codigo)
    assert fila["incrementos"] == Decimal("5000.00")
    assert fila["decrementos"] == Decimal("0.00")
    assert fila["saldo_final"] == Decimal("5000.00")


def test_ecpn_presentacion_comparativa(contab_client, setup_patrimonio, tenant_id):
    data = ECPNService.generar(
        tenant_id=uuid.UUID(str(tenant_id)),
        vigencia=2025,
        vigencia_comparativa=2024,
    )
    assert data["vigencia"] == 2025
    assert data["vigencia_comparativa"] == 2024
    assert isinstance(data["actual"], list)
    assert isinstance(data["comparativa"], list)


def test_ecpn_endpoint(contab_client, setup_patrimonio):
    resp = contab_client.get("/api/contabilidad/ecpn/?vigencia=2025")
    assert resp.status_code == 200
    body = resp.json()
    assert "actual" in body
    assert "comparativa" in body
