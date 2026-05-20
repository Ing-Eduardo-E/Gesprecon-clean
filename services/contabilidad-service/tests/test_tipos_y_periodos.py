"""Tests de tipos de comprobante y períodos contables."""

from __future__ import annotations

import pytest

from cont_core.models import EstadoPeriodo
from tests.factories import crear_periodo, crear_tipo

pytestmark = pytest.mark.django_db


# ----------------------------------------------------------------------
# Tipos de comprobante
# ----------------------------------------------------------------------


def test_crear_tipo_comprobante(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/tipos-comprobante/",
        {"codigo": "CE", "nombre": "Comprobante Egreso", "activo": True},
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["consecutivo_actual"] == 0


def test_tipo_comprobante_codigo_unico(contab_client, tenant_id):
    crear_tipo(tenant_id=tenant_id, codigo="CE")
    resp = contab_client.post(
        "/api/contabilidad/tipos-comprobante/",
        {"codigo": "CE", "nombre": "Duplicado", "activo": True},
        format="json",
    )
    assert resp.status_code in (400, 409)


# ----------------------------------------------------------------------
# Períodos contables
# ----------------------------------------------------------------------


def test_crear_periodo_y_listar(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/periodos/",
        {"vigencia": 2025, "mes": 1},
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["estado"] == EstadoPeriodo.ABIERTA

    listado = contab_client.get("/api/contabilidad/periodos/")
    assert listado.status_code == 200
    assert listado.json()["count"] == 1


def test_periodo_mes_valido(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/periodos/",
        {"vigencia": 2025, "mes": 13},
        format="json",
    )
    assert resp.status_code == 400


def test_periodo_unico_por_tenant_vigencia_mes(contab_client, tenant_id):
    crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=1)
    resp = contab_client.post(
        "/api/contabilidad/periodos/",
        {"vigencia": 2025, "mes": 1},
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_cerrar_y_reabrir_periodo(contab_client, tenant_id):
    periodo = crear_periodo(tenant_id=tenant_id)
    resp_cerrar = contab_client.post(
        f"/api/contabilidad/periodos/{periodo.id}/cerrar/",
        {},
        format="json",
    )
    assert resp_cerrar.status_code == 200
    assert resp_cerrar.json()["estado"] == EstadoPeriodo.CERRADA
    assert resp_cerrar.json()["fecha_cierre"] is not None

    # No se puede cerrar dos veces
    resp_dup = contab_client.post(
        f"/api/contabilidad/periodos/{periodo.id}/cerrar/", {}, format="json"
    )
    assert resp_dup.status_code == 400

    # Reabrir
    resp_abrir = contab_client.post(
        f"/api/contabilidad/periodos/{periodo.id}/abrir/", {}, format="json"
    )
    assert resp_abrir.status_code == 200
    assert resp_abrir.json()["estado"] == EstadoPeriodo.ABIERTA
