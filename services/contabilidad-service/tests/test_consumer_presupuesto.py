"""Tests del consumer Redis Streams para presupuesto (F3.5.g)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_consumer.handlers import (
    HANDLERS,
    handler_presupuesto_ingreso_reconocido,
    handler_presupuesto_op_causada,
    handler_presupuesto_pp_pagada,
)
from cont_core.models import (
    ComprobanteContable,
    ConfiguracionContable,
    EstadoComprobante,
    LibroDiario,
    Naturaleza,
    OrigenReferencia,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def config_completa(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    gasto = crear_cuenta(tenant_id=tid, codigo="510101", nombre="Gasto general", naturaleza=Naturaleza.DEBITO)
    por_pagar = crear_cuenta(tenant_id=tid, codigo="240101", nombre="Por pagar", naturaleza=Naturaleza.CREDITO)
    banco = crear_cuenta(tenant_id=tid, codigo="111005", nombre="Banco", naturaleza=Naturaleza.DEBITO)
    ingresos = crear_cuenta(tenant_id=tid, codigo="411001", nombre="Ingresos", naturaleza=Naturaleza.CREDITO)
    por_cobrar = crear_cuenta(tenant_id=tid, codigo="130101", nombre="Por cobrar", naturaleza=Naturaleza.DEBITO)
    ConfiguracionContable.objects.create(
        tenant_id=tid,
        cuenta_gasto_general=gasto,
        cuenta_por_pagar=por_pagar,
        cuenta_banco=banco,
        cuenta_ingresos=ingresos,
        cuenta_por_cobrar=por_cobrar,
    )
    crear_periodo(tenant_id=tid, vigencia=2025, mes=5)
    return {
        "tid": tid, "gasto": gasto, "por_pagar": por_pagar,
        "banco": banco, "ingresos": ingresos, "por_cobrar": por_cobrar,
    }


def _evt(event_type, tenant_id, id_field, origen_id, monto, fecha="2025-05-15"):
    return {
        "event_type": event_type,
        "data": {
            "tenant_id": str(tenant_id),
            id_field: str(origen_id),
            "fecha": fecha,
            "monto": monto,
        },
    }


def test_handlers_presupuesto_registrados():
    for ev in (
        "presupuesto.op.causada.v1",
        "presupuesto.pp.pagada.v1",
        "presupuesto.ingreso.reconocido.v1",
        "presupuesto.ingreso.recaudado.v1",
    ):
        assert ev in HANDLERS


def test_op_causada_genera_asiento_db_gasto_cr_por_pagar(config_completa):
    op_id = uuid.uuid4()
    handler_presupuesto_op_causada(
        _evt("presupuesto.op.causada.v1", config_completa["tid"], "op_id", op_id, "1000.00")
    )
    comprobante = ComprobanteContable.objects.get(
        tenant_id=config_completa["tid"],
        origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
        origen_id=str(op_id),
    )
    assert comprobante.estado == EstadoComprobante.CONTABILIZADO
    lineas = LibroDiario.objects.filter(
        tenant_id=config_completa["tid"], comprobante=comprobante,
    )
    assert lineas.count() == 2
    db = lineas.get(cuenta=config_completa["gasto"])
    cr = lineas.get(cuenta=config_completa["por_pagar"])
    assert db.debito == Decimal("1000.00")
    assert cr.credito == Decimal("1000.00")


def test_pp_pagada_genera_asiento_db_por_pagar_cr_bancos(config_completa):
    pp_id = uuid.uuid4()
    handler_presupuesto_pp_pagada(
        _evt("presupuesto.pp.pagada.v1", config_completa["tid"], "pp_id", pp_id, "750.00")
    )
    comprobante = ComprobanteContable.objects.get(
        tenant_id=config_completa["tid"],
        origen_referencia=OrigenReferencia.PRESUPUESTO_PP,
    )
    lineas = LibroDiario.objects.filter(comprobante=comprobante)
    db = lineas.get(cuenta=config_completa["por_pagar"])
    cr = lineas.get(cuenta=config_completa["banco"])
    assert db.debito == Decimal("750.00")
    assert cr.credito == Decimal("750.00")


def test_ingreso_reconocido_db_por_cobrar_cr_ingresos(config_completa):
    ing_id = uuid.uuid4()
    handler_presupuesto_ingreso_reconocido(
        _evt("presupuesto.ingreso.reconocido.v1", config_completa["tid"],
             "ingreso_id", ing_id, "2000.00")
    )
    comprobante = ComprobanteContable.objects.get(
        tenant_id=config_completa["tid"],
        origen_referencia=OrigenReferencia.PRESUPUESTO_INGRESO_REC,
    )
    lineas = LibroDiario.objects.filter(comprobante=comprobante)
    db = lineas.get(cuenta=config_completa["por_cobrar"])
    cr = lineas.get(cuenta=config_completa["ingresos"])
    assert db.debito == Decimal("2000.00")
    assert cr.credito == Decimal("2000.00")
