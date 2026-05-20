"""Tests del consumer Redis Streams para nómina (F3.5.f)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_consumer.handlers import (
    HANDLERS,
    handler_nomina_periodo_aprobado,
    handler_nomina_pila_generada,
)
from cont_core.models import (
    ComprobanteEgresoNomina,
    ComprobantePagoPILA,
    ConfiguracionContable,
    DetalleEgresoNomina,
    DetalleEmpleadoPILA,
    EstadoComprobante,
    LibroDiario,
    Naturaleza,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup_nomina(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    gasto = crear_cuenta(tenant_id=tid, codigo="510506", nombre="Sueldos", naturaleza=Naturaleza.DEBITO)
    por_pagar = crear_cuenta(
        tenant_id=tid, codigo="250505", nombre="Por pagar nómina",
        naturaleza=Naturaleza.CREDITO,
    )
    aportes = crear_cuenta(
        tenant_id=tid, codigo="510568", nombre="Aportes patronales",
        naturaleza=Naturaleza.DEBITO,
    )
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
    return {"tid": tid, "gasto": gasto, "por_pagar": por_pagar}


def _evento_nomina(tid, periodo_id, fecha="2025-04-30"):
    return {
        "event_type": "nomina.periodo.aprobado.v1",
        "data": {
            "tenant_id": str(tid),
            "periodo_id": str(periodo_id),
            "fecha_pago": fecha,
            "tipo": "CONSOLIDADO",
            "total_devengado": "5000000.00",
            "total_deducciones": "500000.00",
            "total_aportes_patronales": "400000.00",
            "total_pagar": "4500000.00",
            "detalles": [
                {
                    "empleado_id": str(uuid.uuid4()),
                    "nombre": "Juan",
                    "devengado": "3000000.00",
                    "deduccion": "300000.00",
                    "aporte_patronal": "240000.00",
                },
                {
                    "empleado_id": str(uuid.uuid4()),
                    "nombre": "Ana",
                    "devengado": "2000000.00",
                    "deduccion": "200000.00",
                    "aporte_patronal": "160000.00",
                },
            ],
        },
    }


def _evento_pila(tid, periodo_id, fecha="2025-04-30"):
    return {
        "event_type": "nomina.pila.generada.v1",
        "data": {
            "tenant_id": str(tid),
            "periodo_id": str(periodo_id),
            "fecha_pago": fecha,
            "total_ibc": "5000000.00",
            "total_aportes": "1050000.00",
            "detalles": [
                {
                    "empleado_id": str(uuid.uuid4()),
                    "ibc": "3000000.00",
                    "salud": "255000.00",
                    "pension": "360000.00",
                    "arl": "15660.00",
                    "parafiscales": "270000.00",
                },
            ],
        },
    }


def test_consumer_handlers_registrados():
    assert "nomina.periodo.aprobado.v1" in HANDLERS
    assert "nomina.pila.generada.v1" in HANDLERS


def test_handler_nomina_crea_comprobante_egreso(setup_nomina):
    periodo_id = uuid.uuid4()
    handler_nomina_periodo_aprobado(_evento_nomina(setup_nomina["tid"], periodo_id))

    egreso = ComprobanteEgresoNomina.objects.get(
        tenant_id=setup_nomina["tid"], periodo_nomina_id=periodo_id,
    )
    assert egreso.total_devengado == Decimal("5000000.00")
    assert egreso.comprobante_contable is not None
    assert egreso.comprobante_contable.estado == EstadoComprobante.CONTABILIZADO
    assert DetalleEgresoNomina.objects.filter(comprobante=egreso).count() == 2


def test_handler_nomina_es_idempotente(setup_nomina):
    periodo_id = uuid.uuid4()
    evento = _evento_nomina(setup_nomina["tid"], periodo_id)
    handler_nomina_periodo_aprobado(evento)
    handler_nomina_periodo_aprobado(evento)
    assert ComprobanteEgresoNomina.objects.filter(
        tenant_id=setup_nomina["tid"], periodo_nomina_id=periodo_id,
    ).count() == 1


def test_handler_nomina_genera_asiento_libros(setup_nomina):
    periodo_id = uuid.uuid4()
    handler_nomina_periodo_aprobado(_evento_nomina(setup_nomina["tid"], periodo_id))
    egreso = ComprobanteEgresoNomina.objects.get(
        tenant_id=setup_nomina["tid"], periodo_nomina_id=periodo_id,
    )
    lineas = LibroDiario.objects.filter(
        tenant_id=setup_nomina["tid"], comprobante=egreso.comprobante_contable,
    )
    assert lineas.count() == 2
    db_linea = lineas.get(cuenta=setup_nomina["gasto"])
    cr_linea = lineas.get(cuenta=setup_nomina["por_pagar"])
    assert db_linea.debito == Decimal("5000000.00")
    assert cr_linea.credito == Decimal("5000000.00")


def test_handler_pila_crea_comprobante(setup_nomina):
    periodo_id = uuid.uuid4()
    handler_nomina_pila_generada(_evento_pila(setup_nomina["tid"], periodo_id))
    pila = ComprobantePagoPILA.objects.get(
        tenant_id=setup_nomina["tid"], periodo_nomina_id=periodo_id,
    )
    assert pila.total_aportes == Decimal("1050000.00")
    assert pila.comprobante_contable is not None
    assert DetalleEmpleadoPILA.objects.filter(comprobante_pila=pila).count() == 1


def test_handler_pila_idempotente(setup_nomina):
    periodo_id = uuid.uuid4()
    evento = _evento_pila(setup_nomina["tid"], periodo_id)
    handler_nomina_pila_generada(evento)
    handler_nomina_pila_generada(evento)
    assert ComprobantePagoPILA.objects.filter(
        tenant_id=setup_nomina["tid"], periodo_nomina_id=periodo_id,
    ).count() == 1


def test_handler_sin_periodo_contable_no_explota(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    evento = _evento_nomina(tid, uuid.uuid4(), fecha="2099-01-15")
    # El handler debe loguear warning pero no levantar.
    handler_nomina_periodo_aprobado(evento)
    assert ComprobanteEgresoNomina.objects.filter(tenant_id=tid).count() == 0


def test_handler_sin_cuentas_configuradas_crea_egreso_sin_asiento(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    crear_periodo(tenant_id=tid, vigencia=2025, mes=4)
    handler_nomina_periodo_aprobado(_evento_nomina(tid, uuid.uuid4()))
    egreso = ComprobanteEgresoNomina.objects.get(tenant_id=tid)
    assert egreso.comprobante_contable is None
