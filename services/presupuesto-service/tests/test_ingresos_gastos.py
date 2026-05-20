from __future__ import annotations

from decimal import Decimal

import pytest

from gastos.models import GastoPresupuestal
from ingresos.models import IngresoPresupuestal
from presu_outbox.models import Outbox

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Ingresos
# ---------------------------------------------------------------------------

def test_crear_ingreso(client, rubro_ingreso):
    res = client.post(
        "/api/presupuesto/ingresos/",
        {"rubro": str(rubro_ingreso.id),
         "descripcion": "ICA", "valor_inicial": "1000.00"},
        format="json",
    )
    assert res.status_code == 201, res.content
    ing = IngresoPresupuestal.objects.get()
    assert ing.valor_inicial == Decimal("1000.00")
    assert ing.valor_modificado == Decimal("1000.00")


def test_evento_ingreso_creado(client, rubro_ingreso):
    client.post("/api/presupuesto/ingresos/",
                {"rubro": str(rubro_ingreso.id), "valor_inicial": "100.00"},
                format="json")
    assert Outbox.objects.filter(event_type="presupuesto.ingreso.creado.v1").count() == 1


def test_actualizar_ingreso(client, rubro_ingreso):
    r = client.post("/api/presupuesto/ingresos/",
                    {"rubro": str(rubro_ingreso.id), "valor_inicial": "10.00"},
                    format="json")
    iid = r.json()["id"]
    res = client.patch(f"/api/presupuesto/ingresos/{iid}/",
                       {"descripcion": "Actualizado"}, format="json")
    assert res.status_code == 200
    assert IngresoPresupuestal.objects.get(id=iid).descripcion == "Actualizado"


def test_listar_ingresos(client, rubro_ingreso):
    client.post("/api/presupuesto/ingresos/",
                {"rubro": str(rubro_ingreso.id), "valor_inicial": "1.00"},
                format="json")
    res = client.get("/api/presupuesto/ingresos/")
    assert res.status_code == 200
    assert res.json()["count"] >= 1


# ---------------------------------------------------------------------------
# Gastos
# ---------------------------------------------------------------------------

def test_crear_gasto(client, rubro_gasto):
    res = client.post(
        "/api/presupuesto/gastos/",
        {"rubro": str(rubro_gasto.id),
         "descripcion": "Nómina", "valor_inicial": "5000.00"},
        format="json",
    )
    assert res.status_code == 201
    g = GastoPresupuestal.objects.get()
    assert g.valor_inicial == Decimal("5000.00")
    assert g.valor_modificado == Decimal("5000.00")
    assert g.disponible == Decimal("5000.00")


def test_evento_gasto_creado(client, rubro_gasto):
    client.post("/api/presupuesto/gastos/",
                {"rubro": str(rubro_gasto.id), "valor_inicial": "10.00"},
                format="json")
    assert Outbox.objects.filter(event_type="presupuesto.gasto.creado.v1").count() == 1


def test_endpoint_disponibilidad(client, rubro_gasto):
    r = client.post("/api/presupuesto/gastos/",
                    {"rubro": str(rubro_gasto.id), "valor_inicial": "200.00"},
                    format="json")
    gid = r.json()["id"]
    res = client.get(f"/api/presupuesto/gastos/{gid}/disponibilidad/")
    assert res.status_code == 200
    data = res.json()
    assert data["disponible"] == "200.00"
    assert data["valor_comprometido"] == "0.00"


def test_actualizar_gasto(client, rubro_gasto):
    r = client.post("/api/presupuesto/gastos/",
                    {"rubro": str(rubro_gasto.id), "valor_inicial": "10.00"},
                    format="json")
    gid = r.json()["id"]
    res = client.patch(f"/api/presupuesto/gastos/{gid}/",
                       {"descripcion": "Modificado"}, format="json")
    assert res.status_code == 200
