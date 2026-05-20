"""Tests F3.5.k — Eventos NOMINA_EGRESO_CREADO / NOMINA_PILA_CREADA."""

from __future__ import annotations

import uuid

import pytest

from cont_consumer.handlers import (
    handler_nomina_periodo_aprobado,
    handler_nomina_pila_generada,
)
from cont_core.events import (
    EVENT_NOMINA_EGRESO_CREADO,
    EVENT_NOMINA_PILA_CREADA,
)
from cont_core.models import (
    ConfiguracionContable,
    Naturaleza,
)
from cont_outbox.models import Outbox
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_nomina(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    gasto = crear_cuenta(tenant_id=tid, codigo="510506", nombre="Sueldos")
    por_pagar = crear_cuenta(
        tenant_id=tid, codigo="250505", nombre="Por pagar nómina",
        naturaleza=Naturaleza.CREDITO,
    )
    aportes = crear_cuenta(tenant_id=tid, codigo="510568", nombre="Aportes patr")
    por_pagar_pila = crear_cuenta(
        tenant_id=tid, codigo="250605", nombre="Por pagar PILA",
        naturaleza=Naturaleza.CREDITO,
    )
    ConfiguracionContable.objects.create(
        tenant_id=tid,
        cuenta_gasto_nomina=gasto,
        cuenta_por_pagar_nomina=por_pagar,
        cuenta_aportes_patronales=aportes,
        cuenta_por_pagar_pila=por_pagar_pila,
    )
    crear_periodo(tenant_id=tid, vigencia=2025, mes=4)
    return tid


def _evt_nomina(tid, periodo_id):
    return {
        "event_type": "nomina.periodo.aprobado.v1",
        "data": {
            "tenant_id": str(tid),
            "periodo_id": str(periodo_id),
            "fecha_pago": "2025-04-30",
            "tipo": "CONSOLIDADO",
            "total_devengado": "5000000.00",
            "total_deducciones": "500000.00",
            "total_aportes_patronales": "400000.00",
            "total_pagar": "4500000.00",
            "detalles": [{
                "empleado_id": str(uuid.uuid4()),
                "nombre": "Juan",
                "devengado": "5000000.00",
                "deduccion": "500000.00",
                "aporte_patronal": "400000.00",
            }],
        },
    }


def _evt_pila(tid, periodo_id):
    return {
        "event_type": "nomina.pila.generada.v1",
        "data": {
            "tenant_id": str(tid),
            "periodo_id": str(periodo_id),
            "fecha_pago": "2025-04-30",
            "total_ibc": "5000000.00",
            "total_aportes": "1050000.00",
            "detalles": [],
        },
    }


def test_handler_nomina_emite_egreso_creado(setup_nomina):
    tid = setup_nomina
    periodo_id = uuid.uuid4()
    handler_nomina_periodo_aprobado(_evt_nomina(tid, periodo_id))
    evs = Outbox.objects.filter(
        event_type=EVENT_NOMINA_EGRESO_CREADO, payload__tenant_id=str(tid),
    )
    assert evs.count() == 1
    ev = evs.first()
    assert ev.payload["periodo_nomina_id"] == str(periodo_id)
    assert ev.payload["total_pagar"] == "4500000.00"


def test_handler_nomina_idempotente_un_solo_evento(setup_nomina):
    tid = setup_nomina
    periodo_id = uuid.uuid4()
    evt = _evt_nomina(tid, periodo_id)
    handler_nomina_periodo_aprobado(evt)
    handler_nomina_periodo_aprobado(evt)
    assert Outbox.objects.filter(
        event_type=EVENT_NOMINA_EGRESO_CREADO, payload__tenant_id=str(tid),
    ).count() == 1


def test_handler_pila_emite_pila_creada(setup_nomina):
    tid = setup_nomina
    periodo_id = uuid.uuid4()
    handler_nomina_pila_generada(_evt_pila(tid, periodo_id))
    evs = Outbox.objects.filter(
        event_type=EVENT_NOMINA_PILA_CREADA, payload__tenant_id=str(tid),
    )
    assert evs.count() == 1
    assert evs.first().payload["total_aportes"] == "1050000.00"
