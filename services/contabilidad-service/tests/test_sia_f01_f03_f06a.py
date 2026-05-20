"""Tests SIA F01/F03/F06A (F3.5.i)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.models import (
    ConfiguracionContable,
    Naturaleza,
)
from cont_core.sia_service import SIAF01Service, SIAF03Service, SIAF06AService
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_movs(contab_client, tenant_id):
    """Crea cuentas de 5 clases + período + contabiliza 2 comprobantes."""
    tid = uuid.UUID(str(tenant_id))
    tipo = crear_tipo(tenant_id=tid, codigo="CC")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=6)
    activo = crear_cuenta(tenant_id=tid, codigo="110505", nombre="Caja", naturaleza=Naturaleza.DEBITO)
    pasivo = crear_cuenta(tenant_id=tid, codigo="240101", nombre="Por pagar", naturaleza=Naturaleza.CREDITO)
    ingreso = crear_cuenta(tenant_id=tid, codigo="411001", nombre="Ingreso op", naturaleza=Naturaleza.CREDITO)
    gasto = crear_cuenta(tenant_id=tid, codigo="510101", nombre="Gasto op", naturaleza=Naturaleza.DEBITO)

    # Mov 1: caja DB / ingreso CR — 1000
    p = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=activo.id, cuenta_cr_id=ingreso.id,
        vigencia=2025, mes=6, monto="1000.00",
    )
    r = contab_client.post("/api/contabilidad/comprobantes/", p, format="json")
    cid1 = r.json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid1}/contabilizar/", {}, format="json")

    # Mov 2: gasto DB / pasivo CR — 400
    p2 = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=gasto.id, cuenta_cr_id=pasivo.id,
        vigencia=2025, mes=6, monto="400.00",
    )
    r2 = contab_client.post("/api/contabilidad/comprobantes/", p2, format="json")
    cid2 = r2.json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid2}/contabilizar/", {}, format="json")

    return {
        "tid": tid, "periodo": periodo,
        "activo": activo, "pasivo": pasivo,
        "ingreso": ingreso, "gasto": gasto,
    }


def test_f01_balance_general_resumido(setup_movs):
    contenido, hash_ = SIAF01Service.generar(
        tenant_id=setup_movs["tid"], vigencia=2025, mes=6,
    )
    texto = contenido.decode("utf-8")
    lineas = texto.strip().split("\n")
    assert lineas[0] == "clase;codigo;nombre;saldo"
    # Activo (clase 1) presente con saldo +1000
    assert "1;110505;Caja;1000.00" in texto
    # Pasivo (clase 2)
    assert "2;240101;Por pagar;-400.00" in texto
    # Patrimonio (clase 3) — sin movimientos, no aparece
    assert len(hash_) == 64


def test_f03_estado_resultados(setup_movs):
    contenido, _ = SIAF03Service.generar(
        tenant_id=setup_movs["tid"], vigencia=2025, mes=6,
    )
    texto = contenido.decode("utf-8")
    assert "4;411001;Ingreso op;-1000.00" in texto
    assert "5;510101;Gasto op;400.00" in texto


def test_f01_determinista(setup_movs):
    c1, h1 = SIAF01Service.generar(tenant_id=setup_movs["tid"], vigencia=2025, mes=6)
    c2, h2 = SIAF01Service.generar(tenant_id=setup_movs["tid"], vigencia=2025, mes=6)
    assert c1 == c2
    assert h1 == h2


def test_f06a_agrega_comprobantes_por_origen(contab_client, tenant_id):
    """OP/PP/Ingresos contabilizados se reflejan en F06A."""
    from cont_consumer.handlers import (
        handler_presupuesto_op_causada,
        handler_presupuesto_pp_pagada,
    )

    tid = uuid.UUID(str(tenant_id))
    g = crear_cuenta(tenant_id=tid, codigo="510101", nombre="Gasto", naturaleza=Naturaleza.DEBITO)
    pp = crear_cuenta(tenant_id=tid, codigo="240101", nombre="Por pagar", naturaleza=Naturaleza.CREDITO)
    b = crear_cuenta(tenant_id=tid, codigo="111005", nombre="Banco", naturaleza=Naturaleza.DEBITO)
    ConfiguracionContable.objects.create(
        tenant_id=tid, cuenta_gasto_general=g, cuenta_por_pagar=pp, cuenta_banco=b,
    )
    crear_periodo(tenant_id=tid, vigencia=2025, mes=7)

    handler_presupuesto_op_causada({
        "event_type": "presupuesto.op.causada.v1",
        "data": {"tenant_id": str(tid), "op_id": str(uuid.uuid4()),
                  "fecha": "2025-07-10", "monto": "500.00"},
    })
    handler_presupuesto_pp_pagada({
        "event_type": "presupuesto.pp.pagada.v1",
        "data": {"tenant_id": str(tid), "pp_id": str(uuid.uuid4()),
                  "fecha": "2025-07-15", "monto": "500.00"},
    })

    contenido, _ = SIAF06AService.generar(tenant_id=tid, vigencia=2025, mes=12)
    texto = contenido.decode("utf-8")
    assert "OP_CAUSADA;1;500.00;500.00" in texto
    assert "PP_PAGADA;1;500.00;500.00" in texto


def test_endpoint_sia_f01(contab_client, setup_movs):
    resp = contab_client.get(
        "/api/contabilidad/sia/f01/?vigencia=2025&mes=6"
    )
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["vigencia"] == 2025
    assert len(body["hash_sha256"]) == 64
    assert "Caja" in body["csv"]
