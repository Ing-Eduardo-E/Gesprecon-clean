"""Modificaciones contractuales — Fase C."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


URL = "/api/contratacion/modificaciones/"


def _adicion(contrato, valor="10000.00", dias=0):
    return {
        "contrato": str(contrato.id),
        "tipo": "ADICION",
        "valor": valor,
        "dias": dias,
        "descripcion": "Adición",
        "fecha": "2026-06-01",
    }


def test_crear_adicion_valida(client, crear_contrato_factory):
    c = crear_contrato_factory(valor="100000.00")
    res = client.post(URL, _adicion(c, valor="10000.00"), format="json")
    assert res.status_code == 201, res.content


def test_adicion_supera_50_pct_400(client, crear_contrato_factory):
    """Ley 80 art. 40 par.: adición no puede superar 50% del valor inicial."""
    c = crear_contrato_factory(valor="100000.00")
    res = client.post(URL, _adicion(c, valor="60000.00"), format="json")
    assert res.status_code == 400


def test_prorroga_dias_positivos(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(URL, {
        "contrato": str(c.id), "tipo": "PRORROGA",
        "valor": "0.00", "dias": 30,
        "descripcion": "Prórroga", "fecha": "2026-06-01",
    }, format="json")
    assert res.status_code == 201


def test_prorroga_dias_cero_400(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(URL, {
        "contrato": str(c.id), "tipo": "PRORROGA",
        "valor": "0.00", "dias": 0,
        "descripcion": "x", "fecha": "2026-06-01",
    }, format="json")
    assert res.status_code == 400


def test_aprobar_adicion_actualiza_valor_contrato(client, crear_contrato_factory):
    from decimal import Decimal
    from contratos.models import Contrato
    c = crear_contrato_factory(valor="100000.00")
    r1 = client.post(URL, _adicion(c, valor="20000.00"), format="json")
    mid = r1.json()["id"]
    r2 = client.post(f"{URL}{mid}/aprobar/")
    assert r2.status_code == 200, r2.content
    c.refresh_from_db()
    assert c.valor == Decimal("120000.00")


def test_aprobar_prorroga_actualiza_fecha_fin(client, crear_contrato_factory):
    from datetime import date, timedelta
    c = crear_contrato_factory()
    fecha_inicial = c.fecha_fin
    r1 = client.post(URL, {
        "contrato": str(c.id), "tipo": "PRORROGA",
        "valor": "0.00", "dias": 30,
        "descripcion": "x", "fecha": "2026-06-01",
    }, format="json")
    mid = r1.json()["id"]
    r2 = client.post(f"{URL}{mid}/aprobar/")
    assert r2.status_code == 200
    c.refresh_from_db()
    assert c.fecha_fin == fecha_inicial + timedelta(days=30)


def test_modificacion_emite_evento(client, crear_contrato_factory):
    from proc_outbox.models import Outbox
    c = crear_contrato_factory()
    before = Outbox.objects.filter(
        event_type="contratacion.modificacion.creada.v1").count()
    client.post(URL, _adicion(c, valor="1000.00"), format="json")
    after = Outbox.objects.filter(
        event_type="contratacion.modificacion.creada.v1").count()
    assert after == before + 1
