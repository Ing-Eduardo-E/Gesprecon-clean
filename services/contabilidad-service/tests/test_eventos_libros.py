"""F3.5.k — Evento LIBRO_ACTUALIZADO (NORMAL + REVERSO)."""

from __future__ import annotations

import uuid

import pytest

from cont_core.events import EVENT_LIBRO_ACTUALIZADO
from cont_core.models import ConfiguracionContable, Naturaleza
from cont_outbox.models import Outbox
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def setup(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    tipo = crear_tipo(tenant_id=tid, codigo="CE")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=1)
    caja = crear_cuenta(tenant_id=tid, codigo="110505", naturaleza=Naturaleza.DEBITO)
    banco = crear_cuenta(tenant_id=tid, codigo="111005", naturaleza=Naturaleza.DEBITO)
    gasto = crear_cuenta(tenant_id=tid, codigo="510505", naturaleza=Naturaleza.DEBITO)
    ConfiguracionContable.objects.create(
        tenant_id=tid, cuenta_caja=caja, cuenta_banco=banco,
        cuenta_gasto_general=gasto,
    )
    return {"tid": tid, "tipo": tipo, "periodo": periodo, "gasto": gasto, "banco": banco}


def _crear_y_contabilizar(client, setup, monto="100.00"):
    p = payload_comprobante_balanceado(
        tipo_id=setup["tipo"].id, periodo_id=setup["periodo"].id,
        cuenta_db_id=setup["gasto"].id, cuenta_cr_id=setup["banco"].id, monto=monto,
    )
    r = client.post("/api/contabilidad/comprobantes/", p, format="json")
    cid = r.json()["id"]
    client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")
    return cid


def _evs(tid):
    return Outbox.objects.filter(
        event_type=EVENT_LIBRO_ACTUALIZADO, payload__tenant_id=str(tid),
    )


def test_emite_libro_actualizado_normal(contab_client, setup):
    _crear_y_contabilizar(contab_client, setup)
    evs = _evs(setup["tid"])
    assert evs.count() == 1
    assert evs.first().payload["tipo_movimiento"] == "NORMAL"


def test_emite_libro_actualizado_reverso_al_anular(contab_client, setup):
    cid = _crear_y_contabilizar(contab_client, setup, monto="500.00")
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/",
        {"motivo": "Err"}, format="json",
    )
    evs = _evs(setup["tid"])
    tipos = {e.payload["tipo_movimiento"] for e in evs}
    assert tipos == {"NORMAL", "REVERSO"}
    assert evs.count() == 2
