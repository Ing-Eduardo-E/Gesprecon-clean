"""Tests CRUD de ActivoFijo (F3.5.e)."""

from __future__ import annotations

import datetime as dt
import uuid

import pytest

from cont_core.models import ActivoFijo, CategoriaActivo, Naturaleza
from tests.factories import crear_cuenta

pytestmark = pytest.mark.django_db


@pytest.fixture
def cuentas_activo(tenant_id):
    return {
        "activo": crear_cuenta(
            tenant_id=tenant_id, codigo="152405", nombre="Equipo cómputo",
            naturaleza=Naturaleza.DEBITO,
        ),
        "depr_acum": crear_cuenta(
            tenant_id=tenant_id, codigo="159205", nombre="Depreciación acumulada",
            naturaleza=Naturaleza.CREDITO,
        ),
        "gasto_depr": crear_cuenta(
            tenant_id=tenant_id, codigo="516005", nombre="Gasto depreciación",
            naturaleza=Naturaleza.DEBITO,
        ),
    }


def test_crear_activo_fijo_basico(contab_client, cuentas_activo):
    payload = {
        "codigo": "EQ-001",
        "nombre": "Laptop Dell",
        "categoria": CategoriaActivo.EQUIPOS,
        "fecha_adquisicion": "2025-01-01",
        "costo_historico": "3600000.00",
        "vida_util_meses": 60,
        "valor_residual": "0.00",
        "cuenta_activo": str(cuentas_activo["activo"].id),
        "cuenta_depreciacion_acumulada": str(cuentas_activo["depr_acum"].id),
        "cuenta_gasto_depreciacion": str(cuentas_activo["gasto_depr"].id),
    }
    resp = contab_client.post(
        "/api/contabilidad/activos-fijos/", payload, format="json"
    )
    assert resp.status_code == 201, resp.content
    body = resp.json()
    assert body["codigo"] == "EQ-001"
    assert body["es_depreciable"] is True


def test_codigo_unico_por_tenant(contab_client, cuentas_activo, tenant_id):
    ActivoFijo.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        codigo="EQ-001",
        nombre="x",
        categoria=CategoriaActivo.EQUIPOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico="100.00",
        vida_util_meses=12,
        cuenta_activo=cuentas_activo["activo"],
    )
    resp = contab_client.post(
        "/api/contabilidad/activos-fijos/",
        {
            "codigo": "EQ-001",
            "nombre": "dup",
            "categoria": CategoriaActivo.EQUIPOS,
            "fecha_adquisicion": "2025-01-01",
            "costo_historico": "100.00",
            "vida_util_meses": 12,
            "cuenta_activo": str(cuentas_activo["activo"].id),
        },
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_terreno_no_es_depreciable(contab_client, cuentas_activo):
    payload = {
        "codigo": "TR-001",
        "nombre": "Lote norte",
        "categoria": CategoriaActivo.TERRENOS,
        "fecha_adquisicion": "2025-01-01",
        "costo_historico": "1000000.00",
        "vida_util_meses": 0,
        "cuenta_activo": str(cuentas_activo["activo"].id),
    }
    resp = contab_client.post(
        "/api/contabilidad/activos-fijos/", payload, format="json"
    )
    assert resp.status_code == 201
    assert resp.json()["es_depreciable"] is False


def test_activos_aislados_por_tenant(
    contab_client, cuentas_activo, otro_tenant_client, tenant_id,
):
    ActivoFijo.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        codigo="X-1", nombre="x", categoria=CategoriaActivo.EQUIPOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico="100.00", vida_util_meses=12,
        cuenta_activo=cuentas_activo["activo"],
    )
    resp = otro_tenant_client.get("/api/contabilidad/activos-fijos/")
    assert resp.status_code == 200
    assert resp.json()["count"] == 0
