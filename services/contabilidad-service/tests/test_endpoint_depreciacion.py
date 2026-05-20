"""Tests del endpoint de depreciación de activos fijos (F3.5.e)."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

import pytest

from cont_core.models import (
    ActivoFijo,
    CategoriaActivo,
    DepreciacionMensual,
    EstadoPeriodo,
    Naturaleza,
)
from tests.factories import crear_cuenta, crear_periodo

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def activo_listo(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    activo_cta = crear_cuenta(tenant_id=tid, codigo="152405", nombre="Equipo")
    acum = crear_cuenta(
        tenant_id=tid, codigo="159205", nombre="Depr Acum",
        naturaleza=Naturaleza.CREDITO,
    )
    gasto = crear_cuenta(tenant_id=tid, codigo="516005", nombre="Gasto Depr")
    activo = ActivoFijo.objects.create(
        tenant_id=tid,
        codigo="EQ-100",
        nombre="Servidor",
        categoria=CategoriaActivo.EQUIPOS,
        fecha_adquisicion=dt.date(2025, 1, 1),
        costo_historico=Decimal("1200000.00"),
        vida_util_meses=24,
        valor_residual=Decimal("0.00"),
        cuenta_activo=activo_cta,
        cuenta_depreciacion_acumulada=acum,
        cuenta_gasto_depreciacion=gasto,
    )
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=3)
    return {"activo": activo, "periodo": periodo, "tid": tid}


def test_endpoint_depreciacion_201(contab_client, activo_listo):
    resp = contab_client.post(
        f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/",
        {"vigencia": 2025, "mes": 3},
        format="json",
    )
    assert resp.status_code == 201, resp.content
    body = resp.json()
    assert Decimal(body["valor_depreciacion"]) == Decimal("50000.00")
    assert body["asiento_contable"] is not None


def test_endpoint_depreciacion_409_si_duplicado(contab_client, activo_listo):
    contab_client.post(
        f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/",
        {"vigencia": 2025, "mes": 3},
        format="json",
    )
    resp = contab_client.post(
        f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/",
        {"vigencia": 2025, "mes": 3},
        format="json",
    )
    assert resp.status_code == 409


def test_endpoint_depreciacion_404_periodo_inexistente(contab_client, activo_listo):
    resp = contab_client.post(
        f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/",
        {"vigencia": 2099, "mes": 12},
        format="json",
    )
    assert resp.status_code == 404


def test_endpoint_depreciacion_400_periodo_cerrado(contab_client, activo_listo):
    activo_listo["periodo"].estado = EstadoPeriodo.CERRADA
    activo_listo["periodo"].save()
    resp = contab_client.post(
        f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/",
        {"vigencia": 2025, "mes": 3},
        format="json",
    )
    assert resp.status_code == 400


def test_endpoint_listar_depreciacion_mensual(contab_client, activo_listo):
    contab_client.post(
        f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/",
        {"vigencia": 2025, "mes": 3},
        format="json",
    )
    resp = contab_client.get(
        "/api/contabilidad/depreciacion-mensual/?vigencia=2025&mes=3"
    )
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["count"] == 1
    assert Decimal(body["results"][0]["valor_depreciacion"]) == Decimal("50000.00")
