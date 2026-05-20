"""Tests F3.5.k — Eventos XBRL_R414_GENERADO y IFE_GENERADO."""

from __future__ import annotations

import uuid

import pytest

from cont_core.events import EVENT_IFE_GENERADO, EVENT_XBRL_R414_GENERADO
from cont_core.models import Naturaleza, ReglaXBRL, TipoValorXBRL
from cont_outbox.models import Outbox
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def libro_con_movimientos(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    tipo = crear_tipo(tenant_id=tid, codigo="CC")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=3)
    caja = crear_cuenta(tenant_id=tid, codigo="110505", nombre="Caja")
    ing = crear_cuenta(
        tenant_id=tid, codigo="411001", nombre="Ingreso",
        naturaleza=Naturaleza.CREDITO,
    )
    p = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=caja.id, cuenta_cr_id=ing.id,
        vigencia=2025, mes=3, monto="1500.00",
    )
    cid = contab_client.post("/api/contabilidad/comprobantes/", p, format="json").json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")
    ReglaXBRL.objects.create(
        tenant_id=tid, codigo_xbrl="CGN_CAJA", descripcion="Caja",
        tipo_valor=TipoValorXBRL.MONTO,
        expresion={"cuentas": ["1105"], "factor": 1, "signo_invertido": False},
    )
    return tid


def _evs(event_type, tid):
    return Outbox.objects.filter(event_type=event_type, payload__tenant_id=str(tid))


def test_xbrl_r414_emite_evento(contab_client, libro_con_movimientos):
    tid = libro_con_movimientos
    resp = contab_client.post(
        "/api/contabilidad/xbrl/generar/",
        {"vigencia": 2025, "trimestre": 1}, format="json",
    )
    assert resp.status_code == 201, resp.content
    evs = _evs(EVENT_XBRL_R414_GENERADO, tid)
    assert evs.count() == 1
    ev = evs.first()
    assert ev.payload["vigencia"] == 2025
    assert ev.payload["trimestre"] == 1
    assert len(ev.payload["hash_sha256"]) == 64


def test_xbrl_r414_dedupe_por_hash(contab_client, libro_con_movimientos):
    """Dos generaciones con el mismo contenido no duplican el evento."""
    tid = libro_con_movimientos
    contab_client.post(
        "/api/contabilidad/xbrl/generar/",
        {"vigencia": 2025, "trimestre": 1}, format="json",
    )
    contab_client.post(
        "/api/contabilidad/xbrl/generar/",
        {"vigencia": 2025, "trimestre": 1}, format="json",
    )
    assert _evs(EVENT_XBRL_R414_GENERADO, tid).count() == 1


def test_ife_emite_evento(contab_client, libro_con_movimientos):
    tid = libro_con_movimientos
    resp = contab_client.post(
        "/api/contabilidad/ife/generar/",
        {"vigencia": 2025, "trimestre": 1}, format="json",
    )
    assert resp.status_code == 201, resp.content
    evs = _evs(EVENT_IFE_GENERADO, tid)
    assert evs.count() == 1
    assert evs.first().payload["trimestre"] == 1
