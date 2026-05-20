"""Tests F3.5.k — Evento ACTIVO_DEPRECIADO."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

import pytest

from cont_core.events import EVENT_ACTIVO_DEPRECIADO
from cont_core.models import (
    ActivoFijo,
    CategoriaActivo,
    Naturaleza,
)
from cont_outbox.models import Outbox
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
    crear_periodo(tenant_id=tid, vigencia=2025, mes=3)
    return {"activo": activo, "tid": tid}


def _evs(tid):
    return Outbox.objects.filter(
        event_type=EVENT_ACTIVO_DEPRECIADO, payload__tenant_id=str(tid),
    )


def test_depreciacion_emite_evento(contab_client, activo_listo):
    resp = contab_client.post(
        f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/",
        {"vigencia": 2025, "mes": 3}, format="json",
    )
    assert resp.status_code == 201, resp.content
    evs = _evs(activo_listo["tid"])
    assert evs.count() == 1
    ev = evs.first()
    assert ev.payload["activo_codigo"] == "EQ-100"
    assert ev.payload["vigencia"] == 2025
    assert ev.payload["mes"] == 3
    assert ev.payload["valor_depreciacion"] == "50000.00"


def test_depreciacion_idempotente_no_duplica_evento(contab_client, activo_listo):
    url = f"/api/contabilidad/activos-fijos/{activo_listo['activo'].id}/depreciacion/"
    contab_client.post(url, {"vigencia": 2025, "mes": 3}, format="json")
    r2 = contab_client.post(url, {"vigencia": 2025, "mes": 3}, format="json")
    assert r2.status_code == 409
    assert _evs(activo_listo["tid"]).count() == 1
