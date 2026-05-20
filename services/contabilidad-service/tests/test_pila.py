"""Tests endpoints de PILA (F3.5.f)."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

import pytest

from cont_core.models import ComprobantePagoPILA, DetalleEmpleadoPILA

pytestmark = pytest.mark.django_db


@pytest.fixture
def pila_db(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    pila = ComprobantePagoPILA.objects.create(
        tenant_id=tid,
        periodo_nomina_id=uuid.uuid4(),
        fecha_pago=dt.date(2025, 4, 30),
        vigencia=2025, mes=4,
        total_ibc=Decimal("5000000.00"),
        total_aportes=Decimal("1050000.00"),
    )
    DetalleEmpleadoPILA.objects.create(
        tenant_id=tid, comprobante_pila=pila,
        empleado_id=uuid.uuid4(),
        ibc=Decimal("3000000.00"),
        salud=Decimal("255000.00"),
        pension=Decimal("360000.00"),
    )
    return pila


def test_listar_pila(contab_client, pila_db):
    resp = contab_client.get("/api/contabilidad/pagos-pila/")
    assert resp.status_code == 200
    assert resp.json()["count"] == 1


def test_obtener_detalles_pila(contab_client, pila_db):
    resp = contab_client.get(
        f"/api/contabilidad/pagos-pila/{pila_db.id}/detalles/"
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert Decimal(data[0]["ibc"]) == Decimal("3000000.00")


def test_pila_aislada_por_tenant(otro_tenant_client, pila_db):
    resp = otro_tenant_client.get("/api/contabilidad/pagos-pila/")
    assert resp.status_code == 200
    assert resp.json()["count"] == 0


def test_crear_pila_manual(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/pagos-pila/",
        {
            "periodo_nomina_id": str(uuid.uuid4()),
            "fecha_pago": "2025-06-30",
            "total_ibc": "8000000.00",
            "total_aportes": "1680000.00",
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["mes"] == 6
