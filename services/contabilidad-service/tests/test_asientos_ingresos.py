"""Tests asientos ingresos reconocidos y recaudados (F3.5.g)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_consumer.handlers import (
    handler_presupuesto_ingreso_reconocido,
    handler_presupuesto_ingreso_recaudado,
)
from cont_core.models import (
    ConfiguracionContable,
    LibroMayor,
    Naturaleza,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def cfg_ingresos(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    banco = crear_cuenta(tenant_id=tid, codigo="111005", nombre="Banco", naturaleza=Naturaleza.DEBITO)
    ingresos = crear_cuenta(tenant_id=tid, codigo="411001", nombre="Ingresos", naturaleza=Naturaleza.CREDITO)
    por_cobrar = crear_cuenta(tenant_id=tid, codigo="130101", nombre="Por cobrar", naturaleza=Naturaleza.DEBITO)
    ConfiguracionContable.objects.create(
        tenant_id=tid, cuenta_banco=banco,
        cuenta_ingresos=ingresos, cuenta_por_cobrar=por_cobrar,
    )
    crear_periodo(tenant_id=tid, vigencia=2025, mes=7)
    return {"tid": tid, "banco": banco, "ingresos": ingresos, "por_cobrar": por_cobrar}


def test_ingreso_reconocido_actualiza_mayor(cfg_ingresos):
    handler_presupuesto_ingreso_reconocido({
        "event_type": "presupuesto.ingreso.reconocido.v1",
        "data": {
            "tenant_id": str(cfg_ingresos["tid"]),
            "ingreso_id": str(uuid.uuid4()),
            "fecha": "2025-07-05",
            "monto": "1500.00",
        },
    })
    mayor = {m.cuenta_id: m.saldo for m in LibroMayor.objects.filter(tenant_id=cfg_ingresos["tid"])}
    assert mayor[cfg_ingresos["por_cobrar"].id] == Decimal("1500.00")
    assert mayor[cfg_ingresos["ingresos"].id] == Decimal("-1500.00")


def test_ingreso_recaudado_db_banco_cr_cobrar(cfg_ingresos):
    handler_presupuesto_ingreso_recaudado({
        "event_type": "presupuesto.ingreso.recaudado.v1",
        "data": {
            "tenant_id": str(cfg_ingresos["tid"]),
            "ingreso_id": str(uuid.uuid4()),
            "fecha": "2025-07-20",
            "monto": "800.00",
        },
    })
    mayor = {m.cuenta_id: m.saldo for m in LibroMayor.objects.filter(tenant_id=cfg_ingresos["tid"])}
    assert mayor[cfg_ingresos["banco"].id] == Decimal("800.00")
    assert mayor[cfg_ingresos["por_cobrar"].id] == Decimal("-800.00")


def test_reconocido_y_recaudado_secuencia_cancela_por_cobrar(cfg_ingresos):
    handler_presupuesto_ingreso_reconocido({
        "event_type": "presupuesto.ingreso.reconocido.v1",
        "data": {
            "tenant_id": str(cfg_ingresos["tid"]),
            "ingreso_id": str(uuid.uuid4()),
            "fecha": "2025-07-05",
            "monto": "1000.00",
        },
    })
    handler_presupuesto_ingreso_recaudado({
        "event_type": "presupuesto.ingreso.recaudado.v1",
        "data": {
            "tenant_id": str(cfg_ingresos["tid"]),
            "ingreso_id": str(uuid.uuid4()),
            "fecha": "2025-07-10",
            "monto": "1000.00",
        },
    })
    mayor = {m.cuenta_id: m.saldo for m in LibroMayor.objects.filter(tenant_id=cfg_ingresos["tid"])}
    assert mayor[cfg_ingresos["por_cobrar"].id] == Decimal("0.00")
    assert mayor[cfg_ingresos["banco"].id] == Decimal("1000.00")
    assert mayor[cfg_ingresos["ingresos"].id] == Decimal("-1000.00")
