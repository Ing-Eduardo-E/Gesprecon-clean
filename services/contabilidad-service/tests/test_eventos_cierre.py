"""Tests F3.5.k — Eventos CIERRE_ANUAL_EJECUTADO y APERTURA_EJECUTADA."""

from __future__ import annotations

import uuid

import pytest

from cont_core.events import (
    EVENT_APERTURA_EJECUTADA,
    EVENT_CIERRE_ANUAL_EJECUTADO,
)
from cont_core.models import Naturaleza, ParametrizacionEntidad
from cont_outbox.models import Outbox
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


def _setup_movimiento(contab_client, tid, *, mes, monto):
    tipo = crear_tipo(tenant_id=tid, codigo=f"M{mes}")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=mes)
    caja = crear_cuenta(tenant_id=tid, codigo=f"1105{mes:02d}", naturaleza=Naturaleza.DEBITO)
    ing = crear_cuenta(tenant_id=tid, codigo=f"4110{mes:02d}", naturaleza=Naturaleza.CREDITO)
    p = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=caja.id, cuenta_cr_id=ing.id,
        vigencia=2025, mes=mes, monto=monto,
    )
    cid = contab_client.post("/api/contabilidad/comprobantes/", p, format="json").json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")


def _crea_param(tid):
    cuenta_res = crear_cuenta(
        tenant_id=tid, codigo="311001", nombre="Resultado",
        naturaleza=Naturaleza.CREDITO,
    )
    ParametrizacionEntidad.objects.create(
        tenant_id=tid, razon_social="Ent test", nit="900",
        cuenta_resultado_ejercicio=cuenta_res,
    )


def _evs(event_type, tid):
    return Outbox.objects.filter(event_type=event_type, payload__tenant_id=str(tid))


def test_cierre_anual_emite_evento(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crea_param(tid)
    _setup_movimiento(contab_client, tid, mes=6, monto="1000.00")

    resp = contab_client.post(
        "/api/contabilidad/cierre-anual/", {"vigencia": 2025}, format="json",
    )
    assert resp.status_code == 201, resp.content
    evs = _evs(EVENT_CIERRE_ANUAL_EJECUTADO, tid)
    assert evs.count() == 1
    ev = evs.first()
    assert ev.payload["vigencia"] == 2025
    assert ev.payload["estado"] == "CONTABILIZADO"


def test_cierre_anual_idempotente_un_solo_evento(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crea_param(tid)
    _setup_movimiento(contab_client, tid, mes=6, monto="500.00")
    contab_client.post(
        "/api/contabilidad/cierre-anual/", {"vigencia": 2025}, format="json",
    )
    contab_client.post(
        "/api/contabilidad/cierre-anual/", {"vigencia": 2025}, format="json",
    )
    assert _evs(EVENT_CIERRE_ANUAL_EJECUTADO, tid).count() == 1


def test_apertura_emite_evento(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crea_param(tid)
    _setup_movimiento(contab_client, tid, mes=6, monto="500.00")
    contab_client.post(
        "/api/contabilidad/cierre-anual/", {"vigencia": 2025}, format="json",
    )
    crear_periodo(tenant_id=tid, vigencia=2026, mes=1)
    resp = contab_client.post(
        "/api/contabilidad/apertura/", {"vigencia_siguiente": 2026}, format="json",
    )
    assert resp.status_code == 201, resp.content
    evs = _evs(EVENT_APERTURA_EJECUTADA, tid)
    assert evs.count() == 1
    assert evs.first().payload["vigencia_siguiente"] == 2026
