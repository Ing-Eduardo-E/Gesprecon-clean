"""F3.5.k — Eventos del comprobante contable (CREADO/CONTABILIZADO/ANULADO)."""

from __future__ import annotations

import uuid

import pytest

from cont_core.events import (
    EVENT_COMPROBANTE_ANULADO,
    EVENT_COMPROBANTE_CONTABILIZADO,
    EVENT_COMPROBANTE_CREADO,
)
from cont_core.models import Naturaleza
from cont_outbox.models import Outbox
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def datos_base(tenant_id):
    return {
        "tipo": crear_tipo(tenant_id=tenant_id, codigo="CE"),
        "periodo": crear_periodo(tenant_id=tenant_id, vigencia=2025, mes=1),
        "db": crear_cuenta(
            tenant_id=tenant_id, codigo="1105", nombre="Caja",
            naturaleza=Naturaleza.DEBITO,
        ),
        "cr": crear_cuenta(
            tenant_id=tenant_id, codigo="4135", nombre="Ingreso",
            naturaleza=Naturaleza.CREDITO,
        ),
    }


def _crear(client, base, monto="100.00"):
    payload = payload_comprobante_balanceado(
        tipo_id=base["tipo"].id, periodo_id=base["periodo"].id,
        cuenta_db_id=base["db"].id, cuenta_cr_id=base["cr"].id, monto=monto,
    )
    return client.post("/api/contabilidad/comprobantes/", payload, format="json")


def _evs(event_type, tenant_id):
    return Outbox.objects.filter(
        event_type=event_type, payload__tenant_id=str(tenant_id),
    )


def test_emite_comprobante_creado(contab_client, datos_base, tenant_id):
    resp = _crear(contab_client, datos_base)
    assert resp.status_code == 201
    cid = resp.json()["id"]
    evs = _evs(EVENT_COMPROBANTE_CREADO, tenant_id)
    assert evs.count() == 1
    ev = evs.first()
    assert ev.payload["resource_id"] == cid
    assert ev.payload["estado"] == "BORRADOR"


def test_emite_contabilizado_y_libro_actualizado(contab_client, datos_base, tenant_id):
    resp = _crear(contab_client, datos_base)
    cid = resp.json()["id"]
    r2 = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    assert r2.status_code == 200
    assert _evs(EVENT_COMPROBANTE_CONTABILIZADO, tenant_id).count() == 1


def test_emite_comprobante_anulado_tras_contabilizar(contab_client, datos_base, tenant_id):
    resp = _crear(contab_client, datos_base)
    cid = resp.json()["id"]
    contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json"
    )
    r = contab_client.post(
        f"/api/contabilidad/comprobantes/{cid}/anular/",
        {"motivo": "test"}, format="json",
    )
    assert r.status_code == 200
    assert _evs(EVENT_COMPROBANTE_ANULADO, tenant_id).count() == 1


def test_creado_idempotente_por_dedupe_key(contab_client, datos_base, tenant_id):
    """Re-emitir con la misma dedupe_key no duplica filas."""
    from cont_core.event_emitter import emit
    from django.db import transaction

    resp = _crear(contab_client, datos_base)
    cid = resp.json()["id"]
    base_count = _evs(EVENT_COMPROBANTE_CREADO, tenant_id).count()
    with transaction.atomic():
        emit(
            EVENT_COMPROBANTE_CREADO,
            tenant_id=tenant_id,
            resource_id=cid,
            payload={"estado": "BORRADOR"},
        )
    assert _evs(EVENT_COMPROBANTE_CREADO, tenant_id).count() == base_count
