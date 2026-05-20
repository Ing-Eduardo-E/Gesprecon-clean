"""Tests F3.5.j — CRUD ReglaXBRL + aislamiento por tenant."""

from __future__ import annotations

import uuid

import pytest

pytestmark = pytest.mark.django_db(transaction=True)


def _payload_regla(codigo="CG_ACTIVO_CTE", **over):
    base = {
        "codigo_xbrl": codigo,
        "descripcion": "Activo corriente total",
        "tipo_valor": "MONTO",
        "expresion": {"cuentas": ["11"], "factor": 1, "signo_invertido": False},
        "activo": True,
    }
    base.update(over)
    return base


def test_crud_regla_xbrl(contab_client):
    r = contab_client.post("/api/contabilidad/xbrl/reglas/", _payload_regla(), format="json")
    assert r.status_code == 201, r.content
    rid = r.json()["id"]

    r2 = contab_client.get(f"/api/contabilidad/xbrl/reglas/{rid}/")
    assert r2.status_code == 200

    r3 = contab_client.patch(
        f"/api/contabilidad/xbrl/reglas/{rid}/",
        {"descripcion": "Cambiada"}, format="json",
    )
    assert r3.status_code == 200
    assert r3.json()["descripcion"] == "Cambiada"

    r4 = contab_client.delete(f"/api/contabilidad/xbrl/reglas/{rid}/")
    assert r4.status_code == 204


def test_aislamiento_tenant_reglas(contab_client, otro_tenant_client):
    r = contab_client.post(
        "/api/contabilidad/xbrl/reglas/",
        _payload_regla(codigo="X1"), format="json",
    )
    assert r.status_code == 201
    listado = otro_tenant_client.get("/api/contabilidad/xbrl/reglas/").json()
    if isinstance(listado, dict) and "results" in listado:
        listado = listado["results"]
    assert all(item["codigo_xbrl"] != "X1" for item in listado)


def test_reader_no_puede_crear_regla(contab_reader_client):
    r = contab_reader_client.post(
        "/api/contabilidad/xbrl/reglas/",
        _payload_regla(codigo="RO"), format="json",
    )
    assert r.status_code in (401, 403)
