"""Tests idempotencia consumer presupuesto (F3.5.g)."""

from __future__ import annotations

import uuid

import pytest

from cont_consumer.handlers import (
    handler_presupuesto_ingreso_recaudado,
    handler_presupuesto_ingreso_reconocido,
    handler_presupuesto_op_causada,
    handler_presupuesto_pp_pagada,
)
from cont_core.models import (
    ComprobanteContable,
    ConfiguracionContable,
    Naturaleza,
    OrigenReferencia,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def cfg_min(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    g = crear_cuenta(tenant_id=tid, codigo="510101", nombre="Gasto", naturaleza=Naturaleza.DEBITO)
    pp = crear_cuenta(tenant_id=tid, codigo="240101", nombre="Por pagar", naturaleza=Naturaleza.CREDITO)
    b = crear_cuenta(tenant_id=tid, codigo="111005", nombre="Banco")
    ing = crear_cuenta(tenant_id=tid, codigo="411001", nombre="Ingresos", naturaleza=Naturaleza.CREDITO)
    pc = crear_cuenta(tenant_id=tid, codigo="130101", nombre="Por cobrar")
    ConfiguracionContable.objects.create(
        tenant_id=tid, cuenta_gasto_general=g, cuenta_por_pagar=pp,
        cuenta_banco=b, cuenta_ingresos=ing, cuenta_por_cobrar=pc,
    )
    crear_periodo(tenant_id=tid, vigencia=2025, mes=8)
    return tid


def _evento(et, tid, id_field, oid):
    return {
        "event_type": et,
        "data": {
            "tenant_id": str(tid), id_field: str(oid),
            "fecha": "2025-08-10", "monto": "500.00",
        },
    }


def test_op_idempotente(cfg_min):
    op_id = uuid.uuid4()
    handler_presupuesto_op_causada(_evento("presupuesto.op.causada.v1", cfg_min, "op_id", op_id))
    handler_presupuesto_op_causada(_evento("presupuesto.op.causada.v1", cfg_min, "op_id", op_id))
    assert ComprobanteContable.objects.filter(
        tenant_id=cfg_min, origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
        origen_id=str(op_id),
    ).count() == 1


def test_pp_idempotente(cfg_min):
    pp_id = uuid.uuid4()
    handler_presupuesto_pp_pagada(_evento("presupuesto.pp.pagada.v1", cfg_min, "pp_id", pp_id))
    handler_presupuesto_pp_pagada(_evento("presupuesto.pp.pagada.v1", cfg_min, "pp_id", pp_id))
    assert ComprobanteContable.objects.filter(
        tenant_id=cfg_min, origen_referencia=OrigenReferencia.PRESUPUESTO_PP,
        origen_id=str(pp_id),
    ).count() == 1


def test_ingresos_idempotentes(cfg_min):
    ing_id = uuid.uuid4()
    handler_presupuesto_ingreso_reconocido(
        _evento("presupuesto.ingreso.reconocido.v1", cfg_min, "ingreso_id", ing_id)
    )
    handler_presupuesto_ingreso_reconocido(
        _evento("presupuesto.ingreso.reconocido.v1", cfg_min, "ingreso_id", ing_id)
    )
    handler_presupuesto_ingreso_recaudado(
        _evento("presupuesto.ingreso.recaudado.v1", cfg_min, "ingreso_id", ing_id)
    )
    handler_presupuesto_ingreso_recaudado(
        _evento("presupuesto.ingreso.recaudado.v1", cfg_min, "ingreso_id", ing_id)
    )
    # 2 comprobantes distintos (REC y RECAUD) por mismo ingreso_id, pero no duplicados
    assert ComprobanteContable.objects.filter(
        tenant_id=cfg_min, origen_id=str(ing_id),
    ).count() == 2
