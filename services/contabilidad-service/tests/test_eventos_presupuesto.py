"""Tests F3.5.k — Eventos de integración con presupuesto."""

from __future__ import annotations

import uuid

import pytest

from cont_consumer.handlers import (
    handler_presupuesto_ingreso_reconocido,
    handler_presupuesto_ingreso_recaudado,
    handler_presupuesto_op_causada,
    handler_presupuesto_pp_pagada,
)
from cont_core.events import (
    EVENT_PRES_INGRESO_RECAUDADO,
    EVENT_PRES_INGRESO_RECONOCIDO,
    EVENT_PRES_OP_CONTABILIZADA,
    EVENT_PRES_PP_CONTABILIZADA,
)
from cont_core.models import (
    ConfiguracionContable,
    Naturaleza,
)
from cont_outbox.models import Outbox
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def config_completa(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    gasto = crear_cuenta(tenant_id=tid, codigo="510101", nombre="Gasto")
    por_pagar = crear_cuenta(
        tenant_id=tid, codigo="240101", nombre="Por pagar",
        naturaleza=Naturaleza.CREDITO,
    )
    banco = crear_cuenta(tenant_id=tid, codigo="111005", nombre="Banco")
    ingresos = crear_cuenta(
        tenant_id=tid, codigo="411001", nombre="Ingresos",
        naturaleza=Naturaleza.CREDITO,
    )
    por_cobrar = crear_cuenta(tenant_id=tid, codigo="130101", nombre="Por cobrar")
    ConfiguracionContable.objects.create(
        tenant_id=tid,
        cuenta_gasto_general=gasto,
        cuenta_por_pagar=por_pagar,
        cuenta_banco=banco,
        cuenta_ingresos=ingresos,
        cuenta_por_cobrar=por_cobrar,
    )
    crear_periodo(tenant_id=tid, vigencia=2025, mes=5)
    return tid


def _evt(event_type, tid, id_field, oid, monto="1000.00"):
    return {
        "event_type": event_type,
        "data": {
            "tenant_id": str(tid),
            id_field: str(oid),
            "fecha": "2025-05-15",
            "monto": monto,
        },
    }


def _evs(event_type, tid):
    return Outbox.objects.filter(event_type=event_type, payload__tenant_id=str(tid))


def test_op_causada_emite_evento(config_completa):
    tid = config_completa
    oid = uuid.uuid4()
    handler_presupuesto_op_causada(
        _evt("presupuesto.op.causada.v1", tid, "op_id", oid)
    )
    evs = _evs(EVENT_PRES_OP_CONTABILIZADA, tid)
    assert evs.count() == 1
    assert evs.first().payload["origen_id"] == str(oid)
    assert evs.first().payload["monto"] == "1000.00"


def test_pp_pagada_emite_evento(config_completa):
    tid = config_completa
    oid = uuid.uuid4()
    handler_presupuesto_pp_pagada(
        _evt("presupuesto.pp.pagada.v1", tid, "pp_id", oid, monto="750.00")
    )
    assert _evs(EVENT_PRES_PP_CONTABILIZADA, tid).count() == 1


def test_ingreso_reconocido_emite_evento(config_completa):
    tid = config_completa
    oid = uuid.uuid4()
    handler_presupuesto_ingreso_reconocido(
        _evt("presupuesto.ingreso.reconocido.v1", tid, "ingreso_id", oid, monto="2000.00")
    )
    assert _evs(EVENT_PRES_INGRESO_RECONOCIDO, tid).count() == 1


def test_ingreso_recaudado_emite_evento(config_completa):
    tid = config_completa
    oid = uuid.uuid4()
    handler_presupuesto_ingreso_recaudado(
        _evt("presupuesto.ingreso.recaudado.v1", tid, "ingreso_id", oid, monto="800.00")
    )
    assert _evs(EVENT_PRES_INGRESO_RECAUDADO, tid).count() == 1


def test_op_idempotente_un_solo_evento(config_completa):
    tid = config_completa
    oid = uuid.uuid4()
    evt = _evt("presupuesto.op.causada.v1", tid, "op_id", oid)
    handler_presupuesto_op_causada(evt)
    handler_presupuesto_op_causada(evt)
    assert _evs(EVENT_PRES_OP_CONTABILIZADA, tid).count() == 1
