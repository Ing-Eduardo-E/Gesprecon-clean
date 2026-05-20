"""F3.5.k — Evento ESTADO_FINANCIERO_GENERADO (Balance, ECPN, EFE)."""

from __future__ import annotations

import uuid

import pytest

from cont_core.events import EVENT_ESTADO_FINANCIERO_GENERADO
from cont_outbox.models import Outbox

pytestmark = pytest.mark.django_db(transaction=True)


def _evs(tenant_id, tipo):
    return Outbox.objects.filter(
        event_type=EVENT_ESTADO_FINANCIERO_GENERADO,
        payload__tenant_id=str(tenant_id),
        payload__tipo=tipo,
    )


def test_balance_emite_evento(contab_client, tenant_id):
    resp = contab_client.get(
        "/api/contabilidad/balance-comprobacion/?vigencia=2025&mes=1"
    )
    assert resp.status_code == 200
    assert _evs(tenant_id, "BALANCE").count() == 1


def test_ecpn_emite_evento(contab_client, tenant_id):
    resp = contab_client.get("/api/contabilidad/ecpn/?vigencia=2025")
    assert resp.status_code == 200
    assert _evs(tenant_id, "ECPN").count() == 1


def test_efe_emite_evento(contab_client, tenant_id):
    resp = contab_client.get(
        "/api/contabilidad/efe/?vigencia=2025&metodo=DIRECTO"
    )
    assert resp.status_code == 200
    assert _evs(tenant_id, "EFE").count() == 1


def test_eeff_dedupe_por_tipo_y_vigencia(contab_client, tenant_id):
    """Dos llamadas con los mismos parámetros NO duplican el evento."""
    contab_client.get("/api/contabilidad/balance-comprobacion/?vigencia=2025&mes=1")
    contab_client.get("/api/contabilidad/balance-comprobacion/?vigencia=2025&mes=1")
    assert _evs(tenant_id, "BALANCE").count() == 1
