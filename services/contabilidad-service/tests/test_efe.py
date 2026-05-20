"""Tests del Estado de Flujos de Efectivo (F3.5.d)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.eeff_service import EFEService
from cont_core.models import Naturaleza
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_efe(tenant_id):
    tipo = crear_tipo(tenant_id=tenant_id, codigo="CE")
    periodo = crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=1)
    caja = crear_cuenta(tenant_id=tenant_id, codigo="110505", nombre="Caja", naturaleza=Naturaleza.DEBITO)
    ingreso = crear_cuenta(tenant_id=tenant_id, codigo="413505", nombre="Servicios", naturaleza=Naturaleza.CREDITO)
    inversion = crear_cuenta(
        tenant_id=tenant_id, codigo="160505", nombre="Terrenos", naturaleza=Naturaleza.DEBITO,
    )
    pasivo_fin = crear_cuenta(
        tenant_id=tenant_id, codigo="220505", nombre="Préstamo banca",
        naturaleza=Naturaleza.CREDITO,
    )
    return {
        "tipo": tipo, "periodo": periodo,
        "caja": caja, "ingreso": ingreso,
        "inversion": inversion, "pasivo_fin": pasivo_fin,
    }


def _contabilizar(client, tipo, periodo, db, cr, monto):
    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=db.id, cuenta_cr_id=cr.id, monto=monto,
    )
    r = client.post("/api/contabilidad/comprobantes/", payload, format="json")
    cid = r.json()["id"]
    client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")


def test_efe_clasifica_operacion_inversion_financiacion(
    contab_client, setup_efe, tenant_id
):
    # Operación: caja DB / ingreso CR
    _contabilizar(contab_client, setup_efe["tipo"], setup_efe["periodo"],
                  setup_efe["caja"], setup_efe["ingreso"], "1000.00")
    # Inversión: 160505 DB / caja CR
    _contabilizar(contab_client, setup_efe["tipo"], setup_efe["periodo"],
                  setup_efe["inversion"], setup_efe["caja"], "400.00")
    # Financiación: caja DB / 220505 CR
    _contabilizar(contab_client, setup_efe["tipo"], setup_efe["periodo"],
                  setup_efe["caja"], setup_efe["pasivo_fin"], "300.00")

    data = EFEService.generar(
        tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025, metodo="DIRECTO",
    )
    # Operación: caja(+1000) + ingreso(-1000) + caja(-400) = -400; pasivo no es operación
    # Recalculemos: cuenta caja participa también en inversion/financiación pero
    # se clasifica por código (caja = 11 → no inversion → OPERACION).
    # ingreso=clase 4 → OPERACION
    # inversion=16 → INVERSION
    # pasivo_fin=22 → FINANCIACION
    # neto operacion = (1000 caja) + (-1000 ingreso) + (-400 caja) + (300 caja) = -100
    assert data["flujo_operacion"] == Decimal("-100.00")
    assert data["flujo_inversion"] == Decimal("400.00")
    assert data["flujo_financiacion"] == Decimal("-300.00")


def test_efe_metodo_invalido(contab_client, tenant_id):
    with pytest.raises(ValueError):
        EFEService.generar(
            tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025, metodo="OTRO",
        )


def test_efe_endpoint(contab_client, setup_efe, tenant_id):
    resp = contab_client.get("/api/contabilidad/efe/?vigencia=2025&metodo=INDIRECTO")
    assert resp.status_code == 200
    assert resp.json()["metodo"] == "INDIRECTO"


def test_efe_endpoint_metodo_invalido(contab_client):
    resp = contab_client.get("/api/contabilidad/efe/?vigencia=2025&metodo=XX")
    assert resp.status_code == 400
