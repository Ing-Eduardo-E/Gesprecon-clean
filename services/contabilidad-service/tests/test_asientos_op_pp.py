"""Tests específicos de asientos OP/PP (F3.5.g)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_consumer.handlers import (
    handler_presupuesto_op_causada,
    handler_presupuesto_pp_pagada,
)
from cont_core.models import (
    ComprobanteContable,
    ConfiguracionContable,
    LibroMayor,
    Naturaleza,
    OrigenReferencia,
    TipoComprobante,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def cfg(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    gasto = crear_cuenta(tenant_id=tid, codigo="510101", nombre="Gasto", naturaleza=Naturaleza.DEBITO)
    por_pagar = crear_cuenta(tenant_id=tid, codigo="240101", nombre="Por pagar", naturaleza=Naturaleza.CREDITO)
    banco = crear_cuenta(tenant_id=tid, codigo="111005", nombre="Banco", naturaleza=Naturaleza.DEBITO)
    ConfiguracionContable.objects.create(
        tenant_id=tid, cuenta_gasto_general=gasto,
        cuenta_por_pagar=por_pagar, cuenta_banco=banco,
    )
    crear_periodo(tenant_id=tid, vigencia=2025, mes=6)
    return {"tid": tid, "gasto": gasto, "por_pagar": por_pagar, "banco": banco}


def test_tipo_OP_creado_automaticamente(cfg):
    handler_presupuesto_op_causada({
        "event_type": "presupuesto.op.causada.v1",
        "data": {
            "tenant_id": str(cfg["tid"]),
            "op_id": str(uuid.uuid4()),
            "fecha": "2025-06-10",
            "monto": "500.00",
        },
    })
    assert TipoComprobante.objects.filter(tenant_id=cfg["tid"], codigo="OP").exists()


def test_op_y_pp_actualizan_mayor(cfg):
    # OP causa el pasivo
    handler_presupuesto_op_causada({
        "event_type": "presupuesto.op.causada.v1",
        "data": {
            "tenant_id": str(cfg["tid"]),
            "op_id": str(uuid.uuid4()),
            "fecha": "2025-06-10",
            "monto": "300.00",
        },
    })
    # PP lo paga
    handler_presupuesto_pp_pagada({
        "event_type": "presupuesto.pp.pagada.v1",
        "data": {
            "tenant_id": str(cfg["tid"]),
            "pp_id": str(uuid.uuid4()),
            "fecha": "2025-06-15",
            "monto": "300.00",
        },
    })
    mayor = LibroMayor.objects.filter(tenant_id=cfg["tid"], vigencia=2025, mes=6)
    saldos = {m.cuenta_id: m.saldo for m in mayor}
    # Por pagar: +300 (CR) -300 (DB) = 0
    assert saldos[cfg["por_pagar"].id] == Decimal("0.00")
    # Banco: -300 (CR PP) = -300
    assert saldos[cfg["banco"].id] == Decimal("-300.00")
    # Gasto: +300 (DB OP)
    assert saldos[cfg["gasto"].id] == Decimal("300.00")
