"""Tests período cerrado / sin cuentas para presupuesto (F3.5.g)."""

from __future__ import annotations

import uuid

import pytest

from cont_consumer.handlers import handler_presupuesto_op_causada
from cont_core.models import (
    ComprobanteContable,
    ConfiguracionContable,
    EstadoComprobante,
    EstadoPeriodo,
    Naturaleza,
    OrigenReferencia,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


def test_periodo_cerrado_no_crea_comprobante(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=9)
    periodo.estado = EstadoPeriodo.CERRADA
    periodo.save()

    handler_presupuesto_op_causada({
        "event_type": "presupuesto.op.causada.v1",
        "data": {
            "tenant_id": str(tid),
            "op_id": str(uuid.uuid4()),
            "fecha": "2025-09-15",
            "monto": "100.00",
        },
    })
    assert ComprobanteContable.objects.filter(
        tenant_id=tid, origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
    ).count() == 0


def test_sin_periodo_existente_no_crea(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    # No crear período
    handler_presupuesto_op_causada({
        "event_type": "presupuesto.op.causada.v1",
        "data": {
            "tenant_id": str(tid),
            "op_id": str(uuid.uuid4()),
            "fecha": "2025-10-15",
            "monto": "100.00",
        },
    })
    assert ComprobanteContable.objects.filter(tenant_id=tid).count() == 0


def test_sin_cuentas_configuradas_crea_borrador(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    crear_periodo(tenant_id=tid, vigencia=2025, mes=11)
    # Sin ConfiguracionContable.
    handler_presupuesto_op_causada({
        "event_type": "presupuesto.op.causada.v1",
        "data": {
            "tenant_id": str(tid),
            "op_id": str(uuid.uuid4()),
            "fecha": "2025-11-15",
            "monto": "200.00",
        },
    })
    comprobante = ComprobanteContable.objects.get(
        tenant_id=tid, origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
    )
    assert comprobante.estado == EstadoComprobante.BORRADOR
    assert comprobante.asientos.count() == 0


def test_config_incompleta_crea_borrador(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    crear_periodo(tenant_id=tid, vigencia=2025, mes=12)
    # Solo cuenta_banco, falta cuenta_gasto + cuenta_por_pagar
    banco = crear_cuenta(tenant_id=tid, codigo="111005", nombre="Banco")
    ConfiguracionContable.objects.create(tenant_id=tid, cuenta_banco=banco)

    handler_presupuesto_op_causada({
        "event_type": "presupuesto.op.causada.v1",
        "data": {
            "tenant_id": str(tid),
            "op_id": str(uuid.uuid4()),
            "fecha": "2025-12-10",
            "monto": "100.00",
        },
    })
    comprobante = ComprobanteContable.objects.get(
        tenant_id=tid, origen_referencia=OrigenReferencia.PRESUPUESTO_OP,
    )
    assert comprobante.estado == EstadoComprobante.BORRADOR
    assert comprobante.asientos.count() == 0
