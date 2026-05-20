"""Liquidación — Fase C."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


URL = "/api/contratacion/liquidacion/"


def test_iniciar_liquidacion_desde_terminado(client, crear_contrato_factory):
    c = crear_contrato_factory(estado="TERMINADO")
    res = client.post(URL, {
        "contrato": str(c.id),
        "acta": {"saldo_a_favor": "0.00"},
        "fecha": "2026-12-31",
    }, format="json")
    assert res.status_code == 201, res.content


def test_iniciar_liquidacion_borrador_400(client, crear_contrato_factory):
    c = crear_contrato_factory()  # PERFECCIONADO por default
    res = client.post(URL, {
        "contrato": str(c.id), "acta": {}, "fecha": "2026-12-31",
    }, format="json")
    assert res.status_code == 400


def test_cerrar_liquidacion_marca_contrato_liquidado(client, crear_contrato_factory):
    c = crear_contrato_factory(estado="TERMINADO")
    r1 = client.post(URL, {
        "contrato": str(c.id), "acta": {}, "fecha": "2026-12-31",
    }, format="json")
    lid = r1.json()["id"]
    r2 = client.post(f"{URL}{lid}/cerrar/")
    assert r2.status_code == 200, r2.content
    c.refresh_from_db()
    assert c.estado == "LIQUIDADO"


def test_liquidacion_emite_evento(client, crear_contrato_factory):
    from proc_outbox.models import Outbox
    c = crear_contrato_factory(estado="TERMINADO")
    before = Outbox.objects.filter(
        event_type="contratacion.liquidacion.creada.v1").count()
    client.post(URL, {
        "contrato": str(c.id), "acta": {}, "fecha": "2026-12-31",
    }, format="json")
    after = Outbox.objects.filter(
        event_type="contratacion.liquidacion.creada.v1").count()
    assert after == before + 1
