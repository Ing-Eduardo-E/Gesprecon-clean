"""Tests endpoints de detalles de egreso de nómina (F3.5.f)."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

import pytest

from cont_core.models import ComprobanteEgresoNomina, DetalleEgresoNomina

pytestmark = pytest.mark.django_db


@pytest.fixture
def egreso_con_detalles(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    egreso = ComprobanteEgresoNomina.objects.create(
        tenant_id=tid, tipo="CONSOLIDADO",
        periodo_nomina_id=uuid.uuid4(),
        fecha_pago=dt.date(2025, 4, 30),
        vigencia=2025, mes=4,
    )
    DetalleEgresoNomina.objects.create(
        tenant_id=tid, comprobante=egreso,
        empleado_id=uuid.uuid4(), nombre_empleado="Juan",
        devengado=Decimal("3000000.00"),
        deduccion=Decimal("300000.00"),
        aporte_patronal=Decimal("240000.00"),
    )
    DetalleEgresoNomina.objects.create(
        tenant_id=tid, comprobante=egreso,
        empleado_id=uuid.uuid4(), nombre_empleado="Ana",
        devengado=Decimal("2000000.00"),
        deduccion=Decimal("200000.00"),
        aporte_patronal=Decimal("160000.00"),
    )
    return egreso


def test_endpoint_detalles_lista(contab_client, egreso_con_detalles):
    resp = contab_client.get(
        f"/api/contabilidad/egresos-nomina/{egreso_con_detalles.id}/detalles/"
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    nombres = {row["nombre_empleado"] for row in data}
    assert nombres == {"Juan", "Ana"}


def test_unique_empleado_por_comprobante(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    egreso = ComprobanteEgresoNomina.objects.create(
        tenant_id=tid, tipo="CONSOLIDADO",
        periodo_nomina_id=uuid.uuid4(),
        fecha_pago=dt.date(2025, 4, 30),
        vigencia=2025, mes=4,
    )
    emp_id = uuid.uuid4()
    DetalleEgresoNomina.objects.create(
        tenant_id=tid, comprobante=egreso, empleado_id=emp_id,
    )
    from django.db import IntegrityError
    with pytest.raises(IntegrityError):
        DetalleEgresoNomina.objects.create(
            tenant_id=tid, comprobante=egreso, empleado_id=emp_id,
        )
