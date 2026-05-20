"""Garantías — Fase C."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


URL = "/api/contratacion/garantias/"


def _payload(contrato, **over):
    base = {
        "contrato": str(contrato.id),
        "tipo": "CUMPLIMIENTO",
        "aseguradora": "Seguros XYZ",
        "numero_poliza": "POL-001",
        "fecha_inicio": "2026-01-01",
        "fecha_fin": "2026-12-31",
        "valor_asegurado": "10000.00",  # 10% de 100000 contrato
    }
    base.update(over)
    return base


def test_crear_garantia_cumplimiento(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(URL, _payload(c), format="json")
    assert res.status_code == 201, res.content
    assert res.json()["estado"] == "VIGENTE"


def test_crear_garantia_porcentaje_insuficiente_400(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(URL, _payload(c, valor_asegurado="100.00"), format="json")
    assert res.status_code == 400


def test_crear_garantia_fecha_fin_anterior_400(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(URL, _payload(c, fecha_inicio="2026-12-01",
                                       fecha_fin="2026-01-01"),
                       format="json")
    assert res.status_code == 400


def test_aprobar_garantia(client, crear_contrato_factory):
    c = crear_contrato_factory()
    r1 = client.post(URL, _payload(c), format="json")
    gid = r1.json()["id"]
    r2 = client.post(f"{URL}{gid}/aprobar/")
    assert r2.status_code == 200
    assert r2.json()["estado"] == "VIGENTE"


def test_listar_garantias_por_contrato(client, crear_contrato_factory):
    c = crear_contrato_factory()
    client.post(URL, _payload(c), format="json")
    res = client.get(f"{URL}?contrato={c.id}")
    assert res.status_code == 200
    assert res.json()["count"] >= 1
