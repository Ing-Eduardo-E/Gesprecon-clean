"""Tests del plan único de cuentas."""

from __future__ import annotations

import pytest

from cont_core.models import Naturaleza, PlanCuentas
from tests.factories import crear_cuenta

pytestmark = pytest.mark.django_db


def test_crud_basico_plan_cuentas(contab_client, tenant_id):
    resp = contab_client.post(
        "/api/contabilidad/plan-cuentas/",
        {
            "codigo": "1105",
            "nombre": "Caja general",
            "naturaleza": Naturaleza.DEBITO,
            "nivel": 4,
            "es_imputable": True,
            "activo": True,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    cuenta_id = resp.json()["id"]

    listado = contab_client.get("/api/contabilidad/plan-cuentas/")
    assert listado.status_code == 200
    assert listado.json()["count"] == 1

    detalle = contab_client.get(f"/api/contabilidad/plan-cuentas/{cuenta_id}/")
    assert detalle.status_code == 200
    assert detalle.json()["codigo"] == "1105"


def test_jerarquia_padre_hijo(contab_client, tenant_id):
    padre = crear_cuenta(
        tenant_id=tenant_id, codigo="11", nombre="Disponible",
        naturaleza=Naturaleza.DEBITO, nivel=2, es_imputable=False,
    )
    resp = contab_client.post(
        "/api/contabilidad/plan-cuentas/",
        {
            "codigo": "1105",
            "nombre": "Caja",
            "naturaleza": Naturaleza.DEBITO,
            "nivel": 4,
            "padre": str(padre.id),
            "es_imputable": True,
            "activo": True,
        },
        format="json",
    )
    assert resp.status_code == 201
    hija = PlanCuentas.objects.get(pk=resp.json()["id"])
    assert hija.padre_id == padre.id


def test_codigo_unico_por_tenant(contab_client, tenant_id):
    crear_cuenta(tenant_id=tenant_id, codigo="1105")
    resp = contab_client.post(
        "/api/contabilidad/plan-cuentas/",
        {
            "codigo": "1105",
            "nombre": "Otra",
            "naturaleza": Naturaleza.DEBITO,
            "nivel": 4,
            "es_imputable": True,
        },
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_aislamiento_entre_tenants(contab_client, otro_tenant_client, tenant_id):
    crear_cuenta(tenant_id=tenant_id, codigo="1105")
    # El cliente del otro tenant NO ve la cuenta.
    resp = otro_tenant_client.get("/api/contabilidad/plan-cuentas/")
    assert resp.status_code == 200
    assert resp.json()["count"] == 0
